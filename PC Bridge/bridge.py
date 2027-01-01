"""Local browser bridge for the ESP32 relay and Celio rooms."""

import argparse
import json
import queue
import re
import threading
import time
import webbrowser
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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

import requests
import serial
import socketio
from serial.tools import list_ports

from celio_link import MAX_PLAYERS
from celio_relay import RubyRelaySession, requests_seat

ROOM_CODE = re.compile(r"[0-9]{4}")
# There is no Start button: the link starts by itself when each game enters the
# Cable Club (Celio assigns seats in the order the games get there).
READY_TEXT = "all players present · talk to the Cable Club attendant to start"
SIO_TRACE = re.compile(r"SIO ([0-9A-F]{4}) ([0-9A-F]{4})")


# Official Celio client, src/environments/environment.prod.ts (2027-01-01).
# The server determines the code range. Preserve leading zeroes when joining.
REGIONS = {
    "US": "https://celio-server-us-staging.up.railway.app:443",
    "Asia": "https://celio-server-asia-staging.up.railway.app:443",
}


def server_latency(url):
    """Warm up TLS, then measure /ping over a persistent connection."""
    try:
        with requests.Session() as http:
            with http.get(url + "/ping", timeout=3, allow_redirects=False) as response:
                if response.status_code != 204:
                    return float("inf")
            best = float("inf")
            for _ in range(2):
                started = time.monotonic()
                try:
                    with http.get(url + "/ping", timeout=1.25, allow_redirects=False) as response:
                        if response.status_code == 204:
                            best = min(best, time.monotonic() - started)
                except requests.RequestException:
                    continue
            return best
    except requests.RequestException:
        return float("inf")


def room_servers(override, code):
    if override:
        return [("custom server", override)]
    if code is not None:
        region = "US" if int(code) < 5000 else "Asia"
        return [(region, REGIONS[region])]
    # Only compare regions when creating a room. A join must never cross regions.
    with ThreadPoolExecutor(max_workers=len(REGIONS)) as pool:
        timings = dict(zip(REGIONS, pool.map(server_latency, REGIONS.values())))
    return sorted(REGIONS.items(), key=lambda entry: timings[entry[0]])


def room_info(room, code):
    if (not isinstance(room, dict) or not isinstance(room.get("id"), str)
            or not ROOM_CODE.fullmatch(room["id"]) or (code is not None and code != room["id"])):
        raise RuntimeError("Celio returned an invalid room code.")
    if type(room.get("full")) is bool:  # Original server and local reference servers.
        return {"id": room["id"], "full": room["full"]}
    states = room.get("currentStates")
    count = room.get("currentPlayers")
    slot = room.get("slot")
    if (not isinstance(states, list) or not 2 <= len(states) <= MAX_PLAYERS
            or any(type(state) is not int or not 0 <= state <= 7 for state in states)
            or type(count) is not int or not 1 <= count <= len(states)
            or type(slot) is not int or not 0 <= slot < len(states)):
        raise RuntimeError("Celio returned an invalid player list.")
    # 0 = unused, 1 = waiting, 2..6 = occupied, 7 = disconnected.
    active = sum(2 <= state <= 6 for state in states)
    full = count == active >= 2 and not any(state in (1, 7) for state in states)
    return {"id": room["id"], "full": full}


class CelioRooms:
    def __init__(self, server, notify):
        self.server = server
        self.notify = notify
        self.identity = str(uuid4())
        self.socket = None
        self.seen = set()

    def _open(self, region, url):
        client = socketio.Client(reconnection=False, request_timeout=6)
        self.socket = client
        self.seen.clear()

        def event(kind, data=None):
            if self.socket is not client:
                return True
            event_id = data.get("uuid") if isinstance(data, dict) else None
            if isinstance(event_id, str):
                if event_id in self.seen:
                    return True
                self.seen.add(event_id)
            if kind == "player":
                # partyReady announces a full room. A departed player cancels readiness.
                if not isinstance(data, dict) or data.get("state") not in (1, 7):
                    return True
                kind = "waiting"
            self.notify(kind, None)
            return True

        client.on("partyReady", lambda data=None: event("ready", data))
        client.on("partyNotReady", lambda data=None: event("waiting", data))
        client.on("playerStateChanged", lambda data: event("player", data))
        client.on("sessionClose", lambda data=None: event("closed", data))
        client.on("disconnect", lambda *_: event("disconnected"))
        self.notify("log", f"Celio  Connecting to {region}…")
        client.connect(url, transports=["websocket"],
                       auth={"clientId": self.identity, "protocolVersion": 1}, wait_timeout=6)

    def enter(self, code=None, players=2):
        if code is None and (type(players) is not int or not 2 <= players <= MAX_PLAYERS):
            raise ValueError("Choose 2, 3, or 4 players.")
        if code is not None and (not isinstance(code, str) or not ROOM_CODE.fullmatch(code)):
            raise ValueError("Enter the four-digit room code.")
        self.disconnect()
        servers = room_servers(self.server, code)
        # A failed connection can be retried safely. Never repeat a submitted room request.
        for region, url in servers + servers[:1]:
            try:
                self._open(region, url)
                break
            except (OSError, socketio.exceptions.ConnectionError) as error:
                self.notify("log", f"Celio  Could not reach {region} ({error}).")
                self.disconnect()
        else:
            raise RuntimeError("Could not connect to Celio. Check your internet connection and retry.")
        try:
            event, value = ("sessionCreate", players) if code is None else ("sessionJoin", code)
            result = self.socket.call(event, value, timeout=5)
            if not isinstance(result, dict) or result.get("variant") not in ("Ok", "Err"):
                raise RuntimeError("Celio returned an unexpected room response.")
            if result["variant"] == "Err":
                raise RuntimeError(str(result.get("error", "Room request rejected.")))
            return room_info(result.get("value"), code)
        except socketio.exceptions.TimeoutError:
            self.disconnect()
            raise RuntimeError("Celio did not acknowledge the room request.") from None
        except (OSError, ValueError, RuntimeError, socketio.exceptions.SocketIOError):
            self.disconnect()
            raise

    def leave(self):
        try:
            if self.socket and self.socket.connected:
                self.socket.emit("sessionLeft")
                # The official client allows the unacknowledged leave to flush first.
                time.sleep(0.2)
        finally:
            self.disconnect()

    def disconnect(self):
        client, self.socket = self.socket, None
        if client:
            client.disconnect()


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
        self.notify("log", f"Relay  {line}")
        if line == "FROM_DS DS-HELLO":
            if self.write(b"PONG\n") != 5:
                raise serial.SerialTimeoutException("Incomplete PONG write.")
            self.waiting_for_confirmation = True
            self.notify("radio", "PONG sent. Waiting for the DS to confirm.")
            self.notify("log", "PC → relay  PONG")
        elif line == "Wi-Fi received: DS-HELLO":
            self.waiting_for_confirmation = True
            self.notify("radio", "DS packet received. The relay replies automatically.")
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
PORT_GUIDE = ("Use COM/UART on an ESP32-S3, original ESP32 or C3. "
              "Use native USB on an S2, C5 or C6.")
TOGGLE_GUIDE = ("With the game running, press L+R+SELECT to turn Wi-Fi on. "
                "If already on, toggle it off and back on.")


def port_info(port):
    if port.vid == ESPRESSIF_USB_VID:
        return "ESP32 native USB", ("Native USB detected. For the supplied ESP32-S3 relay, "
                                    "move the cable to the board’s COM/UART socket and click Refresh. "
                                    "Native USB is correct for S2, C5 and C6.")
    if (port.vid, port.pid) == (0x1209, 0xB011):
        return "GBLink USB", "GBLink USB is a separate device. Choose your ESP32 relay port."
    if port.vid in (0x1A86, 0x10C4, 0x0403, 0x067B):
        return "USB to UART", "COM/UART adapter detected. Use this for the original ESP32, S3 or C3 relay."
    return port.description or "Serial", PORT_GUIDE


def serial_worker(port_name, stop, notify, ruby_transport=lambda: None):
    try:
        port = next((p for p in list_ports.comports() if p.device == port_name), None)
        if not port:
            raise serial.SerialException("Port disconnected. Click Refresh and select it again.")
        label, hint = port_info(port)
        with serial.Serial(baudrate=115200, timeout=0.10, write_timeout=0.5) as connection:
            connection.port = port_name
            connection.dtr = False
            connection.rts = False
            connection.open()
            if port.vid == ESPRESSIF_USB_VID:
                connection.dtr = True  # Native USB, including TinyUSB on the S2.
            notify("log", f"Serial  {port_name} open at 115200 baud ({label}). Waiting for DS-HELLO.")
            notify("radio", f"{port_name} open. {TOGGLE_GUIDE}")
            notify("serial_opened", None)
            relay = PacketRelay(connection.write, notify, ruby_transport)
            pending = bytearray()
            received = 0
            ready = False
            deadline = time.monotonic() + 12
            while not stop.is_set():
                chunk = connection.read(min(max(connection.in_waiting, 1), 256))
                received += len(chunk)
                pending.extend(chunk.replace(b"\r", b"\n"))
                while (end := pending.find(b"\n")) != -1:
                    line = pending[:end].strip(b"\x00 \t")
                    del pending[:end + 1]
                    if not line or len(line) > 256:
                        continue
                    line = line.decode("ascii", errors="replace")
                    # A reset banner can be the first thing seen on a UART port.
                    if line.startswith("Ruby Celio USB relay ready"):
                        ready = True
                        relay.waiting_for_confirmation = False
                        deadline = time.monotonic() + 12
                        notify("radio", f"Celio relay ready. {TOGGLE_GUIDE}")
                    elif line in ("Access point failed", "Ruby relay UDP bind failed"):
                        deadline = None
                        relay.waiting_for_confirmation = False
                        notify("radio", f"{line}. Press RESET on the relay and retry.")
                    elif line in ("FROM_DS DS-HELLO", "Wi-Fi received: DS-HELLO"):
                        # Answer every retry. Repeated requests must not postpone the warning.
                        if not relay.waiting_for_confirmation:
                            deadline = time.monotonic() + 5
                    elif line in ("FROM_DS DS-PONG-OK", "Wi-Fi received: DS-PONG-OK"):
                        if relay.waiting_for_confirmation:
                            deadline = None
                    elif line.startswith(("FROM_RUBY ", "FROM_DS SIO")):
                        deadline = None
                    relay.receive(line)
                if len(pending) > 256:
                    pending.clear()
                if deadline is not None and time.monotonic() >= deadline:
                    if relay.waiting_for_confirmation:
                        message = "No DS-PONG-OK after DS-HELLO. Toggle DS Wi-Fi off and on with L+R+SELECT."
                    elif ready:
                        message = f"Relay ready, no DS-HELLO yet. {TOGGLE_GUIDE}"
                    elif received:
                        message = f"{port_name} received data but no Celio greeting. Check the relay firmware. {hint}"
                    else:
                        message = (f"No serial data on {port_name}. {hint} "
                                   "If using COM/UART, press RESET once to check for the relay startup message.")
                    notify("log", f"Serial  {message}")
                    notify("radio", message)
                    deadline = None
    except (OSError, serial.SerialException) as error:
        notify("radio", f"Serial error on {port_name}. Check the cable, close other serial apps and click Refresh.")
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
        self.radio_state = "Select the ESP32 relay port."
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
        self.port_info = {p.device: port_info(p) for p in list_ports.comports()}
        self.ports = sorted(self.port_info)

    def snapshot(self):
        return {
            "ports": self.ports,
            "port_info": self.port_info,
            "port": self.port,
            "serial_status": self.radio_state,
            "serial_connected": self.serial_stop is not None,
            "serial_closing": self.serial_stop is not None and self.serial_stop.is_set(),
            "room_code": self.room_id,
            "room_status": self.room_state,
            "room_pending": self.room_pending,
            "partner_present": self.room_full,
            "link_active": self.ruby_running,
            "needs_fresh_room": bool(self.room_id and self.ruby_used_room and not self.ruby_running),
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
                raise ValueError("Select an available ESP32 relay port.")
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
            if not self.room.socket or not self.room.socket.connected:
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
                if self.ruby_used_room and not self.ruby_running:
                    return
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
                        if self.room_id:
                            self.room_state = "Link stopped. Leave this room and create or join a fresh one."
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
    parser.add_argument("--server", help="Override regional routing with one Celio server URL")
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
