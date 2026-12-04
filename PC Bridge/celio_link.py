"""Celio endpoint for eight-word cable commands."""

from enum import Enum, auto
from queue import Empty, Full, Queue
from struct import Struct
from uuid import uuid4

import socketio


AWAIT_SETTINGS = 0xFF02
HANDSHAKE_RECEIVED = 0xFF03
LINK_CONNECTED = 0xFF05
LINK_RECONNECTING = 0xFF06
LINK_CLOSED = 0xFF07
PLAYER_SETTINGS = 0x10
START_HANDSHAKE = 0x12
CONNECT_LINK = 0x13

SEAT_BLOCK = Struct("<B8H")
BLOCKS_PER_PACKET = 3
DATA_SIZE = SEAT_BLOCK.size * BLOCKS_PER_PACKET
EMPTY_BLOCK = SEAT_BLOCK.pack(0xFF, *([0] * 8))
MAX_BATCH = 1024
MAX_SEQUENCE = (1 << 53) - 1
MAX_PLAYERS = 4


class RubyLinkError(RuntimeError):
    pass


class Phase(Enum):
    IDLE = auto()
    SETTINGS = auto()
    GAME_READY = auto()
    HANDSHAKE = auto()
    WAIT_CONNECT = auto()
    CONNECTABLE = auto()
    LINKED = auto()
    CLOSED = auto()
    FAILED = auto()


def _unsigned(value, limit):
    return type(value) is int and 0 <= value <= limit


def pack_commands(seat, commands):
    """Pack up to three nonpadded commands from a single seat."""
    if not _unsigned(seat, MAX_PLAYERS - 1):
        raise ValueError("Celio seat must be between 0 and 3.")
    commands = tuple(tuple(words) for words in commands)
    if not 1 <= len(commands) <= BLOCKS_PER_PACKET:
        raise ValueError("Send one to three link commands at a time.")
    for words in commands:
        if len(words) != 8 or not all(_unsigned(word, 0xFFFF) for word in words):
            raise ValueError("Each link command needs eight unsigned 16-bit words.")
    blocks = b"".join(SEAT_BLOCK.pack(seat, *words) for words in commands)
    return list(blocks + EMPTY_BLOCK * (BLOCKS_PER_PACKET - len(commands)))


class RubyCelioLink:
    """Attach once to a joined room socket. One caller drives the game-facing methods.

    Socket.IO callbacks validate and enqueue; poll() owns phase and sequence changes.
    A lost connection or an exhausted acknowledgment retry ends this link.
    """

    def __init__(self, socket):
        self.socket = socket
        self.phase = Phase.IDLE
        self.seat = None
        self.player_count = None
        self._inbox = Queue(maxsize=128)
        self._commands_seen = set()
        self._expected = 0
        self._outgoing = 0
        self._pending = {}
        socket.on("deviceCommand", self._receive_command)
        socket.on("deviceData", self._receive_data)

    def _queue(self, event, payload):
        if self.phase in (Phase.IDLE, Phase.CLOSED, Phase.FAILED):
            return False
        try:
            self._inbox.put_nowait((event, payload))
        except Full:
            return False
        return True

    def _receive_command(self, packet):
        if not isinstance(packet, dict):
            return False
        identity, command = packet.get("uuid"), packet.get("command")
        if not isinstance(identity, str) or not 1 <= len(identity) <= 64:
            return False
        if type(command) is not int or command not in (PLAYER_SETTINGS, START_HANDSHAKE, CONNECT_LINK):
            return False
        args = packet.get("args")
        if command == PLAYER_SETTINGS:
            count = args.get("playerCount") if isinstance(args, dict) else None
            if type(count) is not int or not 2 <= count <= MAX_PLAYERS:
                return False
            if not _unsigned(args.get("playerIndex"), count - 1):
                return False
        return self._queue("command", (identity, command, args))

    def _receive_data(self, packets):
        if not isinstance(packets, list) or not 1 <= len(packets) <= MAX_BATCH:
            return False
        validated = []
        for packet in packets:
            if not isinstance(packet, dict) or not _unsigned(packet.get("sequence"), MAX_SEQUENCE):
                return False
            data = packet.get("data")
            if not isinstance(data, list) or len(data) != DATA_SIZE:
                return False
            if not all(_unsigned(value, 255) for value in data):
                return False
            validated.append((packet["sequence"], bytes(data)))
        return self._queue("data", validated)

    def _require(self, phase):
        if self.phase is not phase:
            raise RubyLinkError(f"RSEFRLG is {self.phase.name.lower()}. Expected {phase.name.lower()}.")

    def _call(self, event, payload):
        for _ in range(3):
            try:
                if self.socket.call(event, payload, timeout=1.0) is True:
                    return
                break
            except socketio.exceptions.TimeoutError:
                if not self.socket.connected:
                    break
            except socketio.exceptions.SocketIOError:
                break
        self.phase = Phase.FAILED
        raise RubyLinkError(f"Celio did not acknowledge {event}. Open a new room for a new link.")

    def _status(self, status):
        self._call("deviceStatus", {"uuid": str(uuid4()), "linkStatus": status})

    def start(self):
        """Call only after all players have joined the room."""
        self._require(Phase.IDLE)
        self.phase = Phase.SETTINGS
        self._status(AWAIT_SETTINGS)

    def game_ready(self):
        """The local endpoint has entered link mode for its assigned seat."""
        self._require(Phase.GAME_READY)
        self.phase = Phase.HANDSHAKE
        self._status(HANDSHAKE_RECEIVED)

    def game_connected(self):
        """The local endpoint completed the authorized link transition."""
        self._require(Phase.CONNECTABLE)
        self._status(LINK_CONNECTED)
        self.phase = Phase.LINKED

    def send_commands(self, commands):
        self._require(Phase.LINKED)
        commands = tuple(commands)
        if not 1 <= len(commands) <= MAX_BATCH * BLOCKS_PER_PACKET:
            raise ValueError("Link command batch is empty or too large.")
        packets = [
            {"sequence": self._outgoing + index // BLOCKS_PER_PACKET,
             "data": pack_commands(self.seat, commands[index:index + BLOCKS_PER_PACKET])}
            for index in range(0, len(commands), BLOCKS_PER_PACKET)
        ]
        self._call("deviceData", packets)
        self._outgoing += len(packets)

    def reconnect(self):
        self._require(Phase.LINKED)
        self._status(LINK_RECONNECTING)
        # Seat and Celio packet sequences belong to the room, across serial links.
        self.phase = Phase.GAME_READY

    def close(self):
        if self.phase in (Phase.IDLE, Phase.CLOSED, Phase.FAILED):
            return
        if self.socket.connected:
            self._status(LINK_CLOSED)
        self.phase = Phase.CLOSED

    def _apply_command(self, identity, command, args):
        if identity in self._commands_seen:
            return []
        if command == PLAYER_SETTINGS and self.phase is Phase.SETTINGS:
            self.seat = args["playerIndex"]
            self.player_count = args["playerCount"]
            self.phase = Phase.GAME_READY
            event = ("seat", (self.seat, self.player_count))
        elif command == START_HANDSHAKE and self.phase is Phase.HANDSHAKE:
            self.phase = Phase.CONNECTABLE if self.seat == 0 else Phase.WAIT_CONNECT
            event = ("start_handshake", self.seat)
        elif command == CONNECT_LINK and self.phase is Phase.WAIT_CONNECT:
            self.phase = Phase.CONNECTABLE
            event = ("connect_link", self.seat)
        else:
            self.phase = Phase.FAILED
            raise RubyLinkError(f"Unexpected Celio device command 0x{command:02X}.")
        self._commands_seen.add(identity)
        return [event]

    def _drain_data(self):
        events = []
        while self._expected in self._pending:
            data = self._pending.pop(self._expected)
            self._expected += 1
            for seat, *words in SEAT_BLOCK.iter_unpack(data):
                # Celio clients can zero-fill unused blocks. Ruby's existing
                # cable shim only queues commands with at least one nonzero word.
                if seat < self.player_count and seat != self.seat and any(words):
                    events.append(("command", (seat, tuple(words))))
        return events

    def poll(self, timeout=0):
        """Return events for the game endpoint. Poll on the same thread as send."""
        if self.phase in (Phase.IDLE, Phase.CLOSED, Phase.FAILED):
            return []
        if not self.socket.connected:
            self.phase = Phase.FAILED
            raise RubyLinkError("Disconnected from Celio during the RSEFRLG.")
        if self.phase is Phase.LINKED:
            ready = self._drain_data()
            if ready:
                return ready
        try:
            event, payload = self._inbox.get(timeout=timeout)
        except Empty:
            return []
        if event == "command":
            return self._apply_command(*payload)
        for sequence, data in payload:
            if sequence < self._expected:
                continue
            if sequence >= self._expected + MAX_BATCH:
                self.phase = Phase.FAILED
                raise RubyLinkError("Celio command stream exceeded the receive window.")
            self._pending.setdefault(sequence, data)
        return self._drain_data() if self.phase is Phase.LINKED else []
