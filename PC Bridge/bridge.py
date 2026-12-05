"""Local browser bridge for the S3 packet test and Celio rooms."""

import argparse
import queue
import re
import threading
import json
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hmac import compare_digest
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

# Check HTTPS certificates against the Windows certificate store, which Windows
# keeps up to date, instead of Python's bundled list. An old bundled list does not
# know Let's Encrypt's newer roots and reports the Celio server as expired.
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

import serial
import socketio
from serial.tools import list_ports

from celio_link import MAX_PLAYERS
from celio_relay import RubyRelaySession, requests_seat


CELIO_SERVER = "https://celio-server.up.railway.app:443"
ROOM_CODE = re.compile(r"[0-9]{4}")
# There is no Start button: the link starts by itself when each game enters the
# Cable Club (Celio assigns seats in the order the games get there).
READY_TEXT = "all players present · talk to the Cable Club attendant to start"
SIO_TRACE = re.compile(r"SIO ([0-9A-F]{4}) ([0-9A-F]{4})")


class CelioRooms:
    def __init__(self, server, notify):
        self.server = server
        self.notify = notify
        self.identity = str(uuid4())
        self.socket = socketio.Client(reconnection=False, request_timeout=4)
        self.seen = set()
        self.socket.on("partyReady", lambda data: self._room_event("ready", data))
        self.socket.on("partyNotReady", lambda data: self._room_event("waiting", data))
        self.socket.on("sessionClose", lambda data: self._room_event("closed", data))
        self.socket.on("disconnect", lambda *_: self.notify("disconnected", None))

    def _room_event(self, event, data):
        event_id = data.get("uuid") if isinstance(data, dict) else None
        if isinstance(event_id, str):
            if event_id in self.seen:
                return True
            self.seen.add(event_id)
        self.notify(event, None)
        return True

    def enter(self, code=None, players=2):
        if code is None and (type(players) is not int or not 2 <= players <= MAX_PLAYERS):
            raise ValueError("Choose 2, 3, or 4 players.")
        if code is not None and not ROOM_CODE.fullmatch(code):
            raise ValueError("Enter the four-digit room code.")
        if not self.socket.connected:
            self.seen.clear()
            self.socket.connect(self.server, transports=["websocket"],
                                auth={"clientId": self.identity}, wait_timeout=5)
        try:
            event, value = ("sessionCreate", players) if code is None else ("sessionJoin", code)
            result = self.socket.call(event, value, timeout=5)
        except socketio.exceptions.TimeoutError:
            self.socket.disconnect()
            raise RuntimeError("Celio did not acknowledge the room request.") from None

        if not isinstance(result, dict):
            raise RuntimeError("Celio returned an unexpected room response.")
        if result.get("variant") == "Err":
            raise RuntimeError(str(result.get("error", "Room request rejected.")))
        room = result.get("value")
        if (result.get("variant") != "Ok" or not isinstance(room, dict)
                or not isinstance(room.get("id"), str) or not ROOM_CODE.fullmatch(room["id"])
                or type(room.get("full")) is not bool):
            self.socket.disconnect()
            raise RuntimeError("Celio returned an invalid room code or state.")
        return room

    def leave(self):
        if self.socket.connected:
            self.socket.emit("sessionLeft")

    def disconnect(self):
        self.socket.disconnect()


class PacketRelay:
    def __init__(self, write, notify, ruby_transport=lambda: None):
        self.write = write
        self.notify = notify
        self.waiting_for_confirmation = False
        self.ruby_transport = ruby_transport

    def receive(self, line):
        if line.startswith("FROM_RUBY "):
            transport = self.ruby_transport()
            if transport:
                reply = transport.exchange(line)
                if reply and self.write(reply) != len(reply):
                    raise serial.SerialTimeoutException("Incomplete RSE relay write.")
            elif requests_seat(line):
                self.notify("ruby_request", None)
            return
        if line.startswith(("FROM_DS SIO", "Wi-Fi received: SIO")):
            self.receive_trace(line.partition(" ")[2] if line.startswith("FROM_DS ")
                               else line.removeprefix("Wi-Fi received: "))
            return
        self.notify("log", f"S3  {line}")
        if line == "FROM_DS DS-HELLO":
            if self.write(b"PONG\n") != 5:
                raise serial.SerialTimeoutException("Incomplete PONG write.")
            self.waiting_for_confirmation = True
            self.notify("radio", "PONG sent. Waiting for the DS to confirm.")
            self.notify("log", "PC → S3  PONG")
        elif line == "Wi-Fi received: DS-HELLO":
            self.waiting_for_confirmation = True
            self.notify("radio", "DS packet received. The S3 replies automatically.")
        elif line in ("FROM_DS DS-PONG-OK", "Wi-Fi received: DS-PONG-OK"):
            if self.waiting_for_confirmation:
                self.waiting_for_confirmation = False
                self.notify("radio", "DS Wi-Fi round trip passed.")


    def receive_trace(self, payload):
        if payload == "SIO-TRACE-READY":
            self.notify("radio", "SIO trace ready. Enter the Cable Club.")
            self.notify("log", "SIO  Trace ready")
            return
        diagnostic = {
            "SIO-IPC-OK RFU0": "ARM9 mailbox acknowledged. Cable compatibility patch absent.",
            "SIO-IPC-OK RFU1": "ARM9 mailbox acknowledged. Cable compatibility patch installed.",
            "SIO-IPC-TIMEOUT": "ARM9 mailbox acknowledgment timed out.",
            "SIO-RUBY-ENABLE": "EnableSerial reached the compatibility hook.",
        }.get(payload)
        if diagnostic is not None:
            self.notify("log", f"SIO  {diagnostic}")
            return
        hook_report = re.fullmatch(r"SIO-RUBY-HOOK ([0-9A-F])", payload)
        if hook_report:
            mask = int(hook_report[1], 16)
            names = ("DisableSerial", "LinkMain1", "GetMultiplayerId", "EnableSerial")
            seen = ", ".join(name for index, name in enumerate(names) if mask & (1 << index))
            self.notify("log", f"SIO  Cable hooks: {seen or 'none seen in this capture'}")
            return
        match = SIO_TRACE.fullmatch(payload)
        if match is None:
            self.notify("log", "SIO  Invalid trace record")
            return
        control, send = match.groups()
        self.notify("log", f"SIO  SIOCNT={control} SIOMULTI_SEND={send}")


ESPRESSIF_USB_VID = 0x303A


def uses_native_usb(port_name):
    # The ESP32's own USB port (S2, S3, C3, C5, C6 "USB" firmware). TinyUSB on the
    # S2 only sends once DTR is raised. DTR alone never resets these chips, and
    # boards on a USB-to-UART chip keep DTR and RTS low as before.
    return any(port.device == port_name and port.vid == ESPRESSIF_USB_VID
               for port in list_ports.comports())


def serial_worker(port_name, stop, notify, ruby_transport=lambda: None):
    try:
        with serial.Serial(baudrate=115200, timeout=0.15, write_timeout=0.5) as connection:
            connection.port = port_name
            connection.dtr = False
            connection.rts = False
            connection.open()
            if uses_native_usb(port_name):
                connection.dtr = True
            notify("radio", f"{port_name} open. Press L+R+SELECT in GBARunner 3 to switch Wi-Fi on.")
            notify("serial_opened", None)
            relay = PacketRelay(connection.write, notify, ruby_transport)
            pending = bytearray()
            while not stop.is_set():
                pending.extend(connection.read(min(max(connection.in_waiting, 1), 256)))
                while (end := pending.find(b"\n")) != -1:
                    line = pending[:end].strip()
                    del pending[:end + 1]
                    if 0 < len(line) <= 256:
                        relay.receive(line.decode("ascii", errors="replace"))
                if len(pending) > 256:
                    pending.clear()
    except (OSError, serial.SerialException) as error:
        notify("radio", f"Serial error on {port_name}. Check that the port is free.")
        notify("log", f"Serial error  {error}")
    else:
        notify("radio", f"{port_name} closed.")
    finally:
        notify("serial_closed", None)


HOST = "127.0.0.1"
WEB_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


class Bridge:
    def __init__(self, server):
        self.lock = threading.Lock()
        self.messages = queue.SimpleQueue()
        self.room = CelioRooms(server, self.post)
        self.ports = []
        self.serial_stop = None
        self.serial_ready = False
        self.port = ""
        self.radio_state = "Select the ESP32-S3 serial port."
        self.room_id = ""
        self.room_full = False
        self.room_pending = False
        self.pending_partner = None
        self.room_state = "Create or join a Celio room."
        self.ruby_running = False
        self.ruby_used_room = False
        self.ruby_session = None
        self.activity = deque(maxlen=300)
        self.closing = threading.Event()
        self.serial_thread = None
        self.room_thread = None
        self.relay_thread = None
        self.log("RSEFRLG  Ready. Start the link at the Cable Club.")
        self.refresh_ports()
        self.event_thread = threading.Thread(target=self.run, daemon=True)
        self.event_thread.start()

    def post(self, event, value):
        self.messages.put((event, value))

    def log(self, line):
        self.activity.append(line)

    def refresh_ports(self):
        self.ports = sorted(port.device for port in list_ports.comports())

    def snapshot(self):
        return {
            "ports": self.ports,
            "port": self.port,
            "serial_status": self.radio_state,
            "serial_connected": self.serial_stop is not None,
            "serial_closing": self.serial_stop is not None and self.serial_stop.is_set(),
            "room_code": self.room_id,
            "room_status": self.room_state,
            "room_pending": self.room_pending,
            "partner_present": self.room_full,
            "link_active": self.ruby_running,
            "link_stopping": self.ruby_running and self.ruby_session.stop.is_set(),
            "activity": list(self.activity),
        }

    def apply(self, command):
        action = command.get("action")
        if self.closing.is_set():
            raise ValueError("The bridge is closing.")
        if action == "refresh_ports":
            if self.serial_stop is None:
                self.refresh_ports()
        elif action == "open_port":
            name = command.get("port")
            if self.serial_stop is not None:
                raise ValueError("Close the connected port first.")
            self.refresh_ports()
            if name not in self.ports:
                raise ValueError("Select an available ESP32-S3 port.")
            self.port = name
            self.serial_stop = threading.Event()
            self.radio_state = f"Opening {name}…"
            self.serial_thread = threading.Thread(
                target=serial_worker, args=(name, self.serial_stop, self.post, self.ruby_transport), daemon=True
            )
            self.serial_thread.start()
        elif action == "close_port":
            if self.serial_stop is not None:
                self.serial_stop.set()
                self.radio_state = f"Closing {self.port}…"
        elif action in ("create_room", "join_room"):
            if self.room_id or self.room_pending or self.ruby_running:
                raise ValueError("Finish or leave the current room first.")
            code = None
            players = 2
            if action == "create_room":
                players = command.get("players", 2)
            if action == "join_room":
                code = command.get("code")
                if not isinstance(code, str) or not ROOM_CODE.fullmatch(code):
                    raise ValueError("Enter the four-digit room code.")
            self.pending_partner = None
            self.room_task(lambda: self.room.enter(code, players), "entered",
                           f"Joining room {code}…" if code else "Creating a Celio room…")
        elif action == "leave_room":
            if not self.room_id or self.room_pending or self.ruby_running:
                raise ValueError("Stop the link before leaving the room.")
            self.room_task(self.room.leave, "left", "Leaving the room…")
        elif action == "stop_link":
            if self.ruby_running:
                self.ruby_session.stop.set()
        elif action == "quit":
            self.closing.set()
        else:
            raise ValueError("Unknown bridge action.")

    def ruby_transport(self):
        session = self.ruby_session
        return session.transport if session else None

    def start_counter_link(self):
        if (not self.room_id or self.room_pending or not self.room_full or not self.serial_ready
                or self.serial_stop is None or self.serial_stop.is_set()
                or self.ruby_used_room or self.closing.is_set()):
            return
        self.ruby_session = RubyRelaySession(self.room.socket, self.post)
        self.ruby_running = True
        self.ruby_used_room = True
        self.log("RSEFRLG  Cable Club requested a link. Requesting a Celio seat.")
        self.relay_thread = threading.Thread(target=self.ruby_session.run, daemon=True)
        self.relay_thread.start()

    def room_task(self, action, event, pending_text):
        self.room_pending = True
        self.room_state = pending_text

        def run():
            try:
                self.post(event, action())
            except (OSError, ValueError, RuntimeError, socketio.exceptions.SocketIOError) as error:
                self.post("room_error", str(error))

        self.room_thread = threading.Thread(target=run, daemon=True)
        self.room_thread.start()

    def update_room_status(self, event, value):
        if event == "entered":
            self.room_pending = False
            if not self.room.socket.connected:
                self.room_state = "Disconnected from Celio."
                return
            self.room_id = value["id"]
            self.room_full = value["full"] if self.pending_partner is None else self.pending_partner
            self.pending_partner = None
            self.ruby_session = None
            self.ruby_used_room = False
            suffix = READY_TEXT if self.room_full else "waiting for players"
            self.room_state = f"Room {self.room_id} · {suffix}"
            self.log(f"Celio  Joined room {self.room_id} ({suffix})")
        elif event in ("left", "closed", "disconnected"):
            self.room_id = ""
            self.room_full = False
            if self.ruby_running:
                self.ruby_session.stop.set()
            self.room_state = {"left": "Left the room.", "closed": "Room closed.",
                               "disconnected": "Disconnected from Celio."}[event]
            self.log(f"Celio  {self.room_state}")
            if event == "left":
                self.room_pending = False
        elif event == "room_error":
            self.room_pending = False
            self.room_state = f"Room request failed. {value}"
            self.log(f"Celio  {value}")
        elif event in ("ready", "waiting"):
            full = event == "ready"
            if self.room_pending and not self.room_id:
                self.pending_partner = full
            elif self.room_id and not self.room_pending:
                self.room_full = full
                if not full and self.ruby_running:
                    self.ruby_session.stop.set()
                suffix = READY_TEXT if full else "waiting for players"
                self.room_state = f"Room {self.room_id} · {suffix}"
                self.log(f"Celio  {self.room_state}")

    def run(self):
        while not self.closing.wait(0.05):
            with self.lock:
                for _ in range(100):
                    try:
                        event, value = self.messages.get_nowait()
                    except queue.Empty:
                        break
                    if event == "log":
                        self.log(value)
                    elif event == "radio":
                        self.radio_state = value
                    elif event == "serial_opened":
                        self.serial_ready = True
                    elif event == "serial_closed":
                        self.serial_stop = None
                        self.serial_ready = False
                        self.port = ""
                        if self.ruby_running:
                            self.ruby_session.stop.set()
                    elif event == "ruby_request":
                        self.start_counter_link()
                    elif event == "ruby_stopped":
                        self.ruby_running = False
                        self.log("RSEFRLG  Relay stopped. Create or join a fresh room for another link.")
                    else:
                        self.update_room_status(event, value)

    def close(self):
        self.closing.set()
        self.event_thread.join()
        with self.lock:
            if self.serial_stop is not None:
                self.serial_stop.set()
            if self.ruby_running:
                self.ruby_session.stop.set()
        for thread in (self.serial_thread, self.relay_thread, self.room_thread):
            if thread is not None:
                thread.join(timeout=6)
        self.room.disconnect()


class BridgeServer(ThreadingHTTPServer):
    def __init__(self, port, bridge):
        super().__init__((HOST, port), BridgeRequest)
        self.bridge = bridge
        self.authority = f"{HOST}:{self.server_port}"
        self.origin = f"http://{self.authority}"
        self.key = token_urlsafe(24)
        self.url = f"{self.origin}/#{self.key}"


class BridgeRequest(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass

    def reply(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, value):
        self.reply(status, json.dumps(value).encode("utf-8"), "application/json; charset=utf-8")

    def allowed_host(self):
        if self.headers.get("Host") == self.server.authority:
            return True
        self.send_json(403, {"error": "Open the bridge from the Windows start script."})
        return False

    def authorized(self):
        key = self.headers.get("X-Bridge-Key", "").encode("utf-8")
        return compare_digest(key, self.server.key.encode("ascii"))

    def do_GET(self):
        if not self.allowed_host():
            return
        if self.path in WEB_FILES:
            file, content_type = WEB_FILES[self.path]
            self.reply(200, (Path(__file__).parent / file).read_bytes(), content_type)
        elif self.path == "/api/state":
            if not self.authorized():
                self.send_json(403, {"error": "Open the bridge from the Windows start script."})
                return
            bridge = self.server.bridge
            with bridge.lock:
                state = bridge.snapshot()
            self.send_json(200, state)
        else:
            self.send_json(404, {"error": "Page not found."})

    def do_POST(self):
        if not self.allowed_host():
            return
        if self.path != "/api/action":
            self.send_json(404, {"error": "Page not found."})
            return
        if self.headers.get("Origin") != self.server.origin or not self.authorized():
            self.send_json(403, {"error": "Open the bridge from the Windows start script."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 or self.headers.get_content_type() != "application/json":
                raise ValueError("Invalid bridge request.")
            command = json.loads(self.rfile.read(size))
            if not isinstance(command, dict):
                raise ValueError("Invalid bridge request.")
        except (ValueError, TimeoutError):
            self.send_json(400, {"error": "Invalid bridge request."})
            return
        bridge = self.server.bridge
        try:
            with bridge.lock:
                bridge.apply(command)
                state = bridge.snapshot()
        except (OSError, ValueError) as error:
            self.send_json(400, {"error": str(error)})
            return
        try:
            self.send_json(200, state)
        finally:
            if command.get("action") == "quit":
                threading.Thread(target=self.server.shutdown, daemon=True).start()


def main():
    parser = argparse.ArgumentParser(description="Open the local GBARunner 3 Celio bridge.")
    parser.add_argument("--server", default=CELIO_SERVER, help="Celio server URL")
    parser.add_argument("--port", default=0, type=int, help="Local HTTP port (default: automatically select a free port)")
    parser.add_argument("--no-browser", action="store_true", help="Print the bridge URL for manual opening")
    args = parser.parse_args()
    bridge = Bridge(args.server)
    try:
        with BridgeServer(args.port, bridge) as server:
            print(f"GBARunner 3 Celio: {server.url}", flush=True)
            print("Keep this window open. Use Quit bridge in the browser when finished.", flush=True)
            if not args.no_browser:
                threading.Thread(target=webbrowser.open, args=(server.url,), daemon=True).start()
            try:
                server.serve_forever(poll_interval=0.2)
            except KeyboardInterrupt:
                pass
    finally:
        bridge.close()


if __name__ == "__main__":
    main()
