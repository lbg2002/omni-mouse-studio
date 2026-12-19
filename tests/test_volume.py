import os
import unittest
from unittest.mock import Mock, call, patch

from omni_mouse.config.profiles import ActionSpec
from omni_mouse.daemon import linux_input as li
from omni_mouse.daemon.engine import SmartMouseDaemon, ActiveGestureState


class VolumeTests(unittest.TestCase):
    def setUp(self):
        desktop = patch.dict(os.environ, XDG_CURRENT_DESKTOP="KDE")
        desktop.start()
        self.addCleanup(desktop.stop)
        self.d = SmartMouseDaemon()
        self.d.virtual = Mock()
        self.spec = ActionSpec(kind="gesture_4way",
                               wheel_up={"kind": "media", "media": "VOLUMEUP"},
                               wheel_down={"kind": "media", "media": "VOLUMEDOWN"})
        self.d._gesture = ActiveGestureState("backward", li.BTN_SIDE, self.spec)

    def roll(self, ticks):
        self.d._process_batch([(li.EV_REL, li.REL_WHEEL_HI_RES, 120*ticks),
                               (li.EV_REL, li.REL_WHEEL, ticks),
                               (li.EV_SYN, li.SYN_REPORT, 0)])

    @patch("subprocess.run")
    def test_two_percent_per_detent(self, run):
        for ticks, amount in ((1, "2%+"), (-1, "2%-"), (3, "6%+"), (-2, "4%-")):
            self.roll(ticks)
            run.assert_called_once()
            args = run.call_args.args[0]
            self.assertEqual(args[-2:], ["@DEFAULT_AUDIO_SINK@", amount])
            self.assertEqual("--limit" in args, ticks > 0)
            run.reset_mock()
        self.d.virtual.emit_key_combo.assert_not_called()
        self.d.virtual.emit_mouse.assert_not_called()

    @patch("subprocess.run")
    def test_respects_custom_mapping(self, run):
        self.spec.wheel_up["media"] = "VOLUMEDOWN"
        self.roll(1)
        self.assertEqual(run.call_args.args[0][-1], "2%-")
        self.spec.wheel_up["media"] = "MUTE"
        self.roll(1)
        self.d._gesture.slot = "forward"
        self.roll(-1)
        self.assertEqual(self.d.virtual.emit_key_combo.call_count, 2)
        run.assert_called_once()

    @patch("subprocess.run", side_effect=FileNotFoundError())
    def test_audio_failure_keeps_mouse(self, run):
        self.roll(1)
        self.d.virtual.close.assert_not_called()
        self.d.virtual.emit_key_combo.assert_not_called()
        self.assertIsNone(self.d._action_error)

    @patch("subprocess.run")
    def test_runs_off_input_thread(self, run):
        self.d._action_thread = Mock()
        self.roll(1)
        run.assert_not_called()
        action, _, _ = self.d._action_queue.get_nowait()
        self.assertEqual((action.kind, action.step), ("fine_volume", 1))

    @patch.dict(os.environ, XDG_CURRENT_DESKTOP="ubuntu:GNOME")
    @patch("subprocess.run")
    def test_gnome_one_precise_key_per_detent_no_wpctl(self, run):
        self.roll(1)
        self.roll(-2)
        self.roll(3)
        self.assertEqual(self.d.virtual.emit_key_combo.call_args_list,
                         [call([42, 115])] + [call([42, 114])] * 2 + [call([42, 115])] * 3)
        self.d.virtual.emit_mouse.assert_not_called()
        run.assert_not_called()

    @patch.dict(os.environ, XDG_CURRENT_DESKTOP="GNOME")
    def test_gnome_reverse_mapping_and_plain_media_keys(self):
        self.spec.wheel_up["media"] = "VOLUMEDOWN"
        self.roll(1)
        self.d._gesture.slot = "forward"
        self.roll(-1)
        self.spec.wheel_up["media"] = "MUTE"
        self.roll(1)
        self.assertEqual(self.d.virtual.emit_key_combo.call_args_list,
                         [call([42, 114]), call([114]), call([113])])

    @patch.dict(os.environ, XDG_CURRENT_DESKTOP="GNOME")
    def test_gnome_shift_and_media_key_released(self):
        self.d.virtual = li.VirtualInputPair()
        self.d.virtual.kbd_fd = 42
        with patch.object(self.d.virtual, "_write") as write, patch("time.sleep"):
            self.roll(1)
        self.assertEqual(write.call_args_list, [
            call(42, [(li.EV_KEY, 42, 1), (li.EV_KEY, 115, 1), (li.EV_SYN, 0, 0)]),
            call(42, [(li.EV_KEY, 115, 0), (li.EV_KEY, 42, 0), (li.EV_SYN, 0, 0)]),
        ])

    @patch.dict(os.environ, XDG_CURRENT_DESKTOP="")
    @patch("gi.repository.Gio.bus_get_sync")
    def test_user_service_without_desktop_env(self, get_bus):
        get_bus.return_value.call_sync.return_value.unpack.return_value = (True,)
        self.roll(-1)
        self.roll(1)
        get_bus.assert_called_once()
        self.assertEqual(self.d.virtual.emit_key_combo.call_args_list, [call([42, 114]), call([42, 115])])
