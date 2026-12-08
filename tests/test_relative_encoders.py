import io
from contextlib import redirect_stdout
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


SOURCE = Path(__file__).resolve().parents[1] / 'relative'


class RelativeEncoderTest(unittest.TestCase):
    def setUp(self):
        self.settings = SimpleNamespace(**runpy.run_path(str(SOURCE / 'SMCMixerRelativeSettings.py')))
        self.midi = SimpleNamespace(
            REC_InvalidID=0x7FFFFFFF, REC_Control=1925, REC_UpdateControl=32,
            EncodeRemoteControlID=Mock(side_effect=lambda port, channel, cc: (port, channel, cc)),
        )
        self.device = SimpleNamespace(
            getName=Mock(return_value='SMC-Mixer'), getPortNumber=Mock(return_value=12),
            findEventID=Mock(return_value=1001), getLinkedValue=Mock(return_value=0.25),
        )
        self.increment = Mock(side_effect=self.native_increment)
        self.apply = Mock(side_effect=self.apply_value)
        self.handler = self.load()

    def native_increment(self, event_id, delta, resolution):
        current = self.device.getLinkedValue(event_id)
        return round(max(0, min(1, current + delta * resolution)) * 10000)

    def apply_value(self, event_id, value, flags):
        self.device.getLinkedValue.return_value = value / 10000

    def load(self, mouse=None):
        modules = {
            'channels': SimpleNamespace(incEventValue=self.increment),
            'device': self.device,
            'general': SimpleNamespace(processRECEvent=self.apply),
            'midi': self.midi,
            'SMCMixerRelativeSettings': self.settings,
            '_minilab3_mouse': mouse,
        }
        with patch.dict(sys.modules, modules):
            self.script = runpy.run_path(str(SOURCE / 'device_SMCMixerRelative.py'))
        return self.script['OnControlChange']

    def turn(self, value, cc=110, channel=1):
        event = SimpleNamespace(status=0xB0 | (channel - 1), data1=cc, data2=value,
                                port=99, handled=False)
        self.handler(event)
        return event

    def test_all_eight_ccs_use_their_own_current_link(self):
        values = {cc: 0.25 for cc in range(110, 118)}
        self.device.findEventID.side_effect = lambda control, flags: control[2]
        self.device.getLinkedValue.side_effect = values.__getitem__
        self.apply.side_effect = lambda event_id, value, flags: values.update({event_id: value / 10000})
        for cc in values:
            with self.subTest(cc=cc):
                before = values.copy()
                self.assertTrue(self.turn(65, cc=cc).handled)
                self.assertEqual(values, {**before, cc: 0.2579})
                values[cc] = 0.75
                self.assertTrue(self.turn(63, cc=cc).handled)
                self.assertEqual(values, {**before, cc: 0.7421})
                self.midi.EncodeRemoteControlID.assert_called_with(12, 0, cc)
                self.apply.assert_called_with(cc, 7421, 1925 | 32)

    def test_custom_values_use_configured_order_and_channel(self):
        self.settings.ENCODERS = {(2, 21): (127, 0), (16, 21): (0, 127)}
        self.handler = self.load()
        self.assertTrue(self.turn(127, cc=21, channel=2).handled)
        self.device.findEventID.assert_called_with((12, 1, 21), 1)
        self.increment.assert_called_with(1001, -1, 1 / 127)
        self.assertTrue(self.turn(127, cc=21, channel=16).handled)
        self.device.findEventID.assert_called_with((12, 15, 21), 1)
        self.increment.assert_called_with(1001, 1, 1 / 127)

    def test_fallback_id_packs_port_that_fl_studio_assigned_and_midi_channel(self):
        del self.midi.EncodeRemoteControlID
        self.device.getPortNumber.return_value = 255
        self.settings.ENCODERS = {(16, 127): (19, 110)}
        self.handler = self.load()
        self.assertTrue(self.turn(110, cc=127, channel=16).handled)
        self.device.findEventID.assert_called_once_with((256 << 22) | (15 << 16) | 127, 1)

    def test_other_channels_ccs_and_values_keep_normal_host_routing(self):
        for event in (self.turn(65, cc=16), self.turn(65, cc=109), self.turn(65, cc=118),
                      self.turn(65, channel=2), self.turn(64)):
            self.assertFalse(event.handled)
        self.device.findEventID.assert_not_called()
        self.apply.assert_not_called()

    def test_no_link_or_unavailable_value_passes_through_for_learning(self):
        self.device.findEventID.side_effect = [-1, self.midi.REC_InvalidID, 1001]
        self.device.getLinkedValue.return_value = -1
        for _ in range(3):
            self.assertFalse(self.turn(65).handled)
        self.apply.assert_not_called()

    def test_missing_port_or_api_leaves_events_for_host(self):
        self.device.getPortNumber.return_value = -1
        self.assertFalse(self.turn(63).handled)
        self.device.getPortNumber.return_value = 12
        del self.device.findEventID
        self.handler = self.load()
        self.assertFalse(self.turn(65).handled)
        self.apply.assert_not_called()

    def test_steps_past_limits_are_consumed_without_writing(self):
        self.device.getLinkedValue.return_value = 0
        self.assertTrue(self.turn(63).handled)
        self.device.getLinkedValue.return_value = 1
        self.assertTrue(self.turn(65).handled)
        self.apply.assert_not_called()
        self.assertTrue(self.turn(63).handled)
        self.apply.assert_called_once_with(1001, 9921, 1925 | 32)

    def test_optional_mouse_guard_resumes_from_current_value(self):
        button_down = Mock(return_value=True)
        self.handler = self.load(SimpleNamespace(primary_button_down=button_down))
        self.assertTrue(self.turn(65).handled)
        self.apply.assert_not_called()
        button_down.return_value = False
        self.device.getLinkedValue.return_value = 0.75
        self.assertTrue(self.turn(63).handled)
        self.apply.assert_called_once_with(1001, 7421, 1925 | 32)

    def test_raw_log_includes_unconfigured_cc_without_consuming_it(self):
        self.settings.LOG_RAW_CC = True
        self.handler = self.load()
        with redirect_stdout(io.StringIO()) as output:
            self.assertFalse(self.turn(127, cc=16, channel=9).handled)
        self.assertIn('SMCREL raw ch=9 cc=16 value=127', output.getvalue())
