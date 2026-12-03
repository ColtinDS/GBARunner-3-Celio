"""Reliable command records between a single DS and the Celio room endpoint."""

from collections import deque
from struct import Struct
from threading import Event, Lock
from time import monotonic

from celio_link import Phase, RubyCelioLink, RubyLinkError


WIRE = Struct("<HHIII8H")
FROM_DS = 0x3144
FROM_PC = 0x3150
READY = 1
CONNECTED = 2
CLOSED = 4
OVERFLOW = 8
PEER_WINDOW = 16
REOPEN = 32
SEAT_ASSIGNED = 1
CHILD = 2
START = 4
PERMIT = 8
LINKED = 16
STOPPED = 32
RESTART = 64
QUEUE_SIZE = 128
SEND_WINDOW = 8
CELIO_BATCH_WORD_BLOCKS = 12
ZERO = (0,) * 8


def read_ds_record(line):
    if not line.startswith("FROM_RUBY ") or len(line) != 10 + WIRE.size * 2:
        return None
    try:
        magic, flags, epoch, seq, ack, *words = WIRE.unpack(bytes.fromhex(line[10:]))
    except (ValueError, TypeError):
        return None
    if magic != FROM_DS or not epoch or flags & ~63:
        return None
    return flags, epoch, seq, ack, words


def requests_seat(line):
    record = read_ds_record(line)
    return bool(record and record[0] & READY and not record[0] & (CLOSED | OVERFLOW))


class RubyRelayTransport:
    """Serial owns exchange(). The Celio worker consumes and enqueues commands."""

    def __init__(self):
        self._lock = Lock()
        self._epoch = 0
        self._last_poll = 0
        self._bridge = 0
        self._reset_stream()

    def _reset_stream(self):
        self._game = 0
        self._received = 0
        self._sent = 0
        self._peer_ack = 0
        self._peer_next = 1
        self._poll_count = 0
        self._peer_retry_at = 0
        self._incoming = deque()
        self._pending_ds = {}
        self._outgoing = deque()

    def exchange(self, line):
        record = read_ds_record(line)
        if record is None:
            return None
        flags, epoch, seq, ack, words = record
        with self._lock:
            if self._epoch and epoch != self._epoch:
                next_epoch = self._epoch + 1 if self._epoch < 0xFFFFFFFF else 1
                if not self._bridge & RESTART or epoch != next_epoch:
                    return None
                self._bridge &= SEAT_ASSIGNED | CHILD
                self._reset_stream()
            self._epoch = epoch
            self._last_poll = monotonic()
            self._game |= flags
            self._poll_count += 1
            sequence = 0 if self._game & PEER_WINDOW else self._sent
            data = ZERO
            if not self._bridge & STOPPED:
                if self._bridge & LINKED and self._received < seq <= self._received + SEND_WINDOW:
                    self._pending_ds.setdefault(seq, tuple(words))
                while len(self._incoming) < QUEUE_SIZE and self._received + 1 in self._pending_ds:
                    self._received += 1
                    self._incoming.append(self._pending_ds.pop(self._received))
                if self._peer_ack < ack <= self._sent:
                    for _ in range(ack - self._peer_ack):
                        self._outgoing.popleft()
                    self._peer_ack = ack
                    self._peer_retry_at = self._poll_count + SEND_WINDOW
                sequence, data = self._peer_response()
            reply = WIRE.pack(FROM_PC, self._bridge, epoch, sequence, self._received, *data)
        return b"TO_RUBY " + reply.hex().upper().encode("ascii") + b"\n"

    def _peer_response(self):
        if not self._game & PEER_WINDOW:
            if not self._outgoing:
                return self._sent, ZERO
            self._sent = self._peer_ack + 1
            return self._sent, self._outgoing[0]

        if self._peer_next <= self._peer_ack or (
                self._sent > self._peer_ack and self._poll_count >= self._peer_retry_at):
            self._peer_next = self._peer_ack + 1
            self._peer_retry_at = self._poll_count + SEND_WINDOW
        index = self._peer_next - self._peer_ack - 1
        if index >= min(SEND_WINDOW, len(self._outgoing)):
            return 0, ZERO
        sequence = self._peer_next
        self._peer_next += 1
        if self._sent == self._peer_ack:
            self._peer_retry_at = self._poll_count + SEND_WINDOW
        self._sent = max(self._sent, sequence)
        return sequence, self._outgoing[index]

    def traffic(self):
        with self._lock:
            return self._received, self._peer_ack, self._peer_ack + len(self._outgoing)

    def accepted_commands(self):
        with self._lock:
            return self._received

    def game_state(self):
        with self._lock:
            return self._epoch, self._game, self._last_poll

    def add_flags(self, flags):
        with self._lock:
            self._bridge |= flags

    def take_commands(self):
        with self._lock:
            return [self._incoming.popleft() for _ in range(min(CELIO_BATCH_WORD_BLOCKS, len(self._incoming)))]

    def return_command(self, words):
        with self._lock:
            if len(self._outgoing) == QUEUE_SIZE:
                raise RubyLinkError("The DS stopped acknowledging peer commands.")
            self._outgoing.append(words)


class RubyRelaySession:
    def __init__(self, socket, notify):
        self.transport = RubyRelayTransport()
        self.link = RubyCelioLink(socket)
        self.notify = notify
        self.stop = Event()
        self.report_at = 0
        self.forwarded = 0

    def step(self):
        epoch, game, last_poll = self.transport.game_state()
        if not epoch:
            if not self.link.socket.connected:
                raise RubyLinkError("Celio room disconnected before the DS contacted the bridge.")
            return True
        if game & OVERFLOW:
            accepted = self.transport.accepted_commands()
            raise RubyLinkError(f"The game's outgoing command queue filled after {accepted} commands reached the PC.")
        if game & CLOSED:
            self.notify("log", "RSEFRLG  The game ended the link.")
            return False
        if monotonic() - last_poll >= 5:
            raise RubyLinkError("The DS stopped polling the S3 relay.")
        if self.link.phase is Phase.IDLE:
            if not game & READY:
                return True
            self.link.start()
        for event, value in self.link.poll():
            if event == "seat":
                self.transport.add_flags(SEAT_ASSIGNED | (CHILD if value else 0))
                self.notify("log", f"RSEFRLG  Celio assigned seat {value}.")
            elif event == "start_handshake":
                self.transport.add_flags(START | (0 if value else PERMIT))
                self.notify("log", "RSEFRLG  Celio started the link handshake.")
            elif event == "connect_link":
                self.transport.add_flags(PERMIT)
            elif event == "command":
                self.transport.return_command(value)

        if game & READY and not game & REOPEN and self.link.phase is Phase.GAME_READY:
            self.link.game_ready()
        if game & CONNECTED and self.link.phase is Phase.CONNECTABLE:
            self.link.game_connected()
            self.transport.add_flags(LINKED)
            self.notify("log", "RSEFRLG  Link connected.")
            self.report_at = monotonic() + 4
        if self.link.phase is Phase.LINKED:
            commands = self.transport.take_commands()
            if commands:
                self.link.send_commands(commands)
                self.forwarded += len(commands)
            if game & REOPEN and self.forwarded == self.transport.accepted_commands():
                self.link.reconnect()
                self.transport.add_flags(RESTART)
                self.forwarded = 0
                self.notify("log", "RSEFRLG  Both players closed the cable link. Waiting for the next handshake in this room.")
                return True
            now = monotonic()
            if now >= self.report_at:
                accepted, applied, pending_total = self.transport.traffic()
                self.notify("log", f"RSEFRLG  DS to PC {accepted}, to Celio {self.forwarded}. "
                                    f"Peer to DS game {applied}/{pending_total}.")
                self.report_at = now + 4
        return True

    def run(self):
        try:
            while not self.stop.is_set() and self.step():
                self.stop.wait(0.01)
        except RubyLinkError as error:
            self.notify("log", f"RSEFRLG  {error}")
        finally:
            self.transport.add_flags(STOPPED)
            try:
                self.link.close()
            except RubyLinkError as error:
                self.notify("log", f"RSEFRLG  {error}")
            self.notify("ruby_stopped", None)
