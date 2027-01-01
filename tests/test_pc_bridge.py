"""Offline tests for PC Bridge routing and serial I/O. No hardware or network required."""

import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "PC Bridge"))
import bridge  # noqa: E402


def port(vid, pid=1):
    return SimpleNamespace(vid=vid, pid=pid, device="COM42", description="Test adapter")


def serial_test(parts, vid=0x10C4):
    events, sent = [], []
    stop = threading.Event()
    now = [0]
    chunks = list(parts)

    class Adapter:
        def __init__(self, **settings):
            assert settings["baudrate"] == 115200
            self.opened = False

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.opened = False

        def open(self):
            assert self.port == "COM42" and not self.dtr and not self.rts
            self.opened = True

        @property
        def in_waiting(self):
            return len(chunks[0]) if chunks and isinstance(chunks[0], bytes) else 0

        def read(self, n):
            assert self.opened and self.dtr == (vid == 0x303A) and not self.rts
            if not chunks:
                stop.set()
                return b""
            c = chunks.pop(0)
            if isinstance(c, int):
                now[0] += c
                return b""
            if len(c) > n:
                chunks.insert(0, c[n:])
            return c[:n]

        def write(self, data):
            sent.append(data)
            return len(data)

    with (
        patch.object(bridge.list_ports, "comports", return_value=[port(vid)]),
        patch.object(bridge.serial, "Serial", Adapter),
        patch.object(bridge, "time", SimpleNamespace(monotonic=lambda: now[0])),
    ):
        bridge.serial_worker("COM42", stop, lambda k, v: events.append((k, v)))
    return (
        [v for k, v in events if k == "radio"],
        sent,
        [v for k, v in events if k == "log"],
    )


HELLO = b"FROM_DS DS-HELLO\r\n"
OK = b"FROM_DS DS-PONG-OK\r\n"
PASS = "DS Wi-Fi round trip passed."
BOOT = b"Ruby Celio USB relay ready\r\n"


class BridgeTests(unittest.TestCase):
    def test_framing(self):
        for vid in (0x10C4, 0x1A86, 0x303A):
            statuses, writes, activity = serial_test(
                [
                    b"\xff\xfd\n",
                    BOOT,
                    b"\x00FROM_DS D",
                    b"S-HEL",
                    b"LO\r",
                    b"\nSENT_TO_DS PONG\r\n" + OK,
                    45,
                ],
                vid,
            )
            self.assertEqual(writes, [b"PONG\n"])
            self.assertIn(PASS, statuses)
            self.assertIn("DS-HELLO", " ".join(activity))
            self.assertIn("DS-PONG-OK", " ".join(activity))

    def test_silent_ports(self):
        for vid in (0x10C4, 0x303A):
            statuses, writes, _ = serial_test([13, 10], vid)
            self.assertEqual(len([v for v in statuses if "No serial data" in v]), 1)
            self.assertIn("COM/UART", statuses[-2])
            self.assertNotIn(PASS, statuses)
            self.assertFalse(writes)

    def test_relay_waits_for_ds(self):
        statuses, writes, _ = serial_test([BOOT, 14])
        self.assertIn("Relay ready, no DS-HELLO", statuses[-2])
        self.assertFalse(writes)

    def test_timeout_then_recovery(self):
        statuses, writes, activity = serial_test([HELLO, 1, HELLO, 5, HELLO + OK, 20])
        self.assertEqual(writes, [b"PONG\n"] * 3)
        self.assertIn("No DS-PONG-OK", " ".join(activity))
        self.assertEqual(statuses[-2], PASS)

    def test_no_false_pass(self):
        for data in (
            [OK],
            [HELLO, 11],
            [HELLO, BOOT, OK],
            [b"ignored\n"],
            [b"FROM_DS DS-HELLO?\n", OK],
        ):
            self.assertNotIn(PASS, serial_test(data)[0])

    def test_access_point_errors(self):
        for error in (b"Access point failed", b"Ruby relay UDP bind failed"):
            self.assertIn(error.decode(), serial_test([error + b"\n", 15])[0][-2])

    def test_port_labels(self):
        self.assertIn("S3", bridge.port_info(port(0x303A))[1])
        self.assertIn("UART", bridge.port_info(port(0x1A86))[0])
        self.assertIn("GBLink", bridge.port_info(port(0x1209, 0xB011))[0])

    def test_join_regions(self):
        for code, label in [
            ("0000", "US"),
            ("4999", "US"),
            ("5000", "Asia"),
            ("9999", "Asia"),
        ]:
            self.assertEqual(
                bridge.room_servers(None, code), [(label, bridge.REGIONS[label])]
            )
        self.assertEqual(
            bridge.room_servers("http://localhost:4444", "9999")[0][1],
            "http://localhost:4444",
        )

    def test_host_latency(self):
        with patch.object(
            bridge,
            "server_latency",
            side_effect=lambda url: 0.25 if "asia" in url else 0.45,
        ):
            self.assertEqual(bridge.room_servers(None, None)[0][0], "Asia")

    def test_legacy_and_current_rooms(self):
        self.assertTrue(bridge.room_info({"id": "0002", "full": True}, "0002")["full"])
        for states, players, full in [
            ([2, 1, 0, 0], 1, False),
            ([2, 2, 0, 0], 2, True),
            ([2, 2, 1, 0], 2, False),
            ([2, 2, 2, 0], 3, True),
            ([2, 2, 2, 2], 4, True),
            ([2, 7, 0, 0], 1, False),
        ]:
            self.assertEqual(
                bridge.room_info(
                    {
                        "id": "0042",
                        "slot": 0,
                        "currentPlayers": players,
                        "currentStates": states,
                    },
                    None,
                )["full"],
                full,
            )
        for bad in [
            None,
            {},
            {"id": "1234", "currentStates": [2, 7]},
            {"id": "2222", "full": True},
        ]:
            with self.assertRaises(RuntimeError):
                bridge.room_info(bad, "1234")

    def test_failed_connection_fallback_and_no_duplicate_submission(self):
        mock1, mock2 = Mock(), Mock()
        mock1.connect.side_effect = bridge.socketio.exceptions.ConnectionError(
            "timeout"
        )
        mock2.call.side_effect = bridge.socketio.exceptions.TimeoutError()
        rooms = bridge.CelioRooms(None, Mock())
        with (
            patch.object(bridge.socketio, "Client", side_effect=[mock1, mock2]),
            patch.object(bridge, "server_latency", return_value=1),
            self.assertRaises(RuntimeError),
        ):
            rooms.enter()
        self.assertFalse(mock1.call.called)
        mock2.call.assert_called_once_with("sessionCreate", 2, timeout=5)
        self.assertEqual(mock2.connect.call_args.kwargs["auth"]["protocolVersion"], 1)
        self.assertIsNone(rooms.socket)

    def test_old_events_ignored_and_code_passed_as_text(self):
        first, second = Mock(), Mock()
        first.call.return_value = {
            "variant": "Ok",
            "value": {"id": "0456", "full": False},
        }
        second.call.return_value = {
            "variant": "Ok",
            "value": {
                "id": "6123",
                "slot": 1,
                "currentPlayers": 2,
                "currentStates": [2, 2, 0, 0],
            },
        }
        events = []
        rooms = bridge.CelioRooms(None, lambda e, v: events.append((e, v)))
        with patch.object(bridge.socketio, "Client", side_effect=[first, second]):
            rooms.enter("0456")
            first.call.assert_called_once_with("sessionJoin", "0456", timeout=5)
            rooms.leave()
            rooms.enter("6123")
            old = dict(c.args for c in first.on.call_args_list)
            handlers = dict(c.args for c in second.on.call_args_list)
            old["disconnect"]("old")
            old["partyReady"]({})
            self.assertEqual([k for k, v in events], ["log", "log"])
            self.assertTrue(handlers["partyReady"]({"uuid": "a"}))
            self.assertTrue(handlers["partyReady"]({"uuid": "a"}))
            self.assertTrue(
                handlers["playerStateChanged"]({"state": 7, "slot": 0, "uuid": "b"})
            )
            self.assertEqual([k for k, v in events], ["log", "log", "ready", "waiting"])
            rooms.disconnect()


if __name__ == "__main__":
    unittest.main(verbosity=2)
