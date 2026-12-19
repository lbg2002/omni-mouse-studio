"""Input timing and read-only telemetry invariants, with no real device access."""
import json
from pathlib import Path
import shutil
import socket
import subprocess
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from omni_mouse.config.profiles import ActionSpec
from omni_mouse.daemon import linux_input as li
from omni_mouse.daemon.engine import ActiveGestureState, SmartMouseDaemon
from omni_mouse.ui import server


class InputTests(unittest.TestCase):
    def setUp(self):
        self.d = SmartMouseDaemon()
        self.d.virtual.emit_mouse = Mock()

    def test_motion_does_not_resolve_unused_bindings(self):
        with patch.object(self.d._active_prof_cached, "get_binding") as resolve:
            self.d._process_batch([(li.EV_REL, li.REL_X, 2), (li.EV_SYN, li.SYN_REPORT, 0)])
        resolve.assert_not_called()
        self.d.virtual.emit_mouse.assert_called_once()

    def test_tap_has_two_reports_no_delay(self):
        frames = []
        self.d.virtual.emit_mouse = lambda events, sync: frames.append((events, sync))
        with patch("time.sleep") as sleep:
            self.d._execute_action(ActionSpec(kind="passthrough"), native_btn=li.BTN_EXTRA)
        self.assertEqual(frames, [([(li.EV_KEY, li.BTN_EXTRA, v)], True) for v in (1, 0)])
        self.assertFalse(self.d._forwarded_buttons)
        sleep.assert_not_called()

    def test_hold_check_is_throttled_and_dropped_release_still_recovers(self):
        self.d.reader = Mock()
        check = self.d.reader.is_button_physically_held
        check.side_effect = [True, False]
        self.d._gesture = ActiveGestureState("forward", li.BTN_EXTRA, ActionSpec(), started_at=0)
        for i in range(45):
            self.d._validate_gesture_alive(0.31 + i / 1000)
        self.assertEqual(check.call_count, 1)
        self.d._validate_gesture_alive(0.37)
        self.assertIsNone(self.d._gesture)

    def test_partial_client_does_not_delay_motion(self):
        server_end, client = socket.socketpair()
        with server_end, client:
            self.d._ipc_sock = Mock()
            self.d._ipc_sock.accept.return_value = (server_end, None)
            self.d._handle_ipc_client()
            self.assertFalse(server_end.getblocking())
            fd = server_end.fileno()
            client.sendall(b'{"cmd":')
            self.d._service_clients([fd], time.monotonic())
            self.assertIn(fd, self.d._clients)
            self.d._process_batch([(li.EV_REL, li.REL_Y, 1)])
            self.d.virtual.emit_mouse.assert_called_once()
            client.sendall(b'"status"}')
            self.d._service_clients([fd], time.monotonic())
            client.settimeout(1)
            self.assertTrue(json.loads(client.recv(16384))["ok"])
            self.assertFalse(self.d._clients)

    def test_silent_client_expires(self):
        conn, client = socket.socketpair()
        with conn, client:
            self.d._clients[conn.fileno()] = (conn, 10.0, b"")
            self.d._service_clients([], 11.0)
            self.assertEqual(conn.fileno(), -1)
            self.assertFalse(self.d._clients)

    def test_offline_selection_releases_other_mouse(self):
        self.d.config.daemon_enabled = True
        self.d.config.preferred_model = "inphic_w1"
        self.d.device_model = "delux_m618xsd"
        self.d._virtual_ready = True
        old = self.d.reader = Mock(fd=42)
        with patch("os.fstat", return_value=SimpleNamespace(st_ino=12)), \
             patch("os.stat", return_value=SimpleNamespace(st_ino=12)), \
             patch("omni_mouse.daemon.engine.find_supported_mouse_evdev", return_value=None), \
             patch("omni_mouse.daemon.engine.find_inaccessible_mouse_evdev", return_value=[]):
            self.d._sync_grab_state()
        old.close.assert_called_once()
        self.assertIsNone(self.d.reader)


class ViewTests(unittest.TestCase):
    def test_connected_w1_uses_one_hid_pass_no_evdev_scan(self):
        b = server.StudioBackendState()
        b.selected_model = "auto"
        with patch.object(server, "list_m618xsd_nodes", return_value=[]), \
             patch.object(server, "list_inphic_w1_nodes", return_value=[SimpleNamespace(path="hid")]) as hid, \
             patch.object(server, "list_supported_mouse_evdev") as evdev:
            self.assertEqual(b.get_current_hardware_view()["node"], "hid")
            hid.assert_called_once()
            evdev.assert_not_called()

    def test_unplug_does_not_leave_old_receiver_online(self):
        b = server.StudioBackendState()
        b.selected_model = "delux_m618xsd"
        b._delux_cache.update(connected=True, node="old")
        with patch.object(server, "list_m618xsd_nodes", return_value=[]):
            hw = b.get_current_hardware_view()
            self.assertFalse(hw["connected"])
            self.assertEqual(hw["node"], "")

    @unittest.skipUnless(shutil.which("node"), "Node is needed to test browser scheduling")
    def test_preview_scheduler(self):
        subprocess.run(["node", str(Path(__file__).with_name("preview.cjs"))], check=True, timeout=15)
