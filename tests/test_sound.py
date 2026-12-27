# Copyright (C) 2026 Sugar Labs
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import os
import subprocess
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.abspath(os.path.join(_TESTS_DIR, '..', 'src'))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)


def _ensure_gi_environment():
    """Provide lightweight fallback stubs only if gi/sugar3 are absent."""
    try:
        import gi  # noqa: F401
        import sugar3  # noqa: F401
        return False
    except ImportError:
        pass

    class _FakeSignal(object):
        def __init__(self):
            self._receivers = []

        def connect(self, receiver):
            self._receivers.append(receiver)

        def send(self, sender, **kwargs):
            for receiver in self._receivers:
                receiver(sender=sender, **kwargs)

    gi_mod = types.ModuleType('gi')
    gi_repo = types.ModuleType('gi.repository')
    gi_repo.Gio = MagicMock()
    gi_repo.GLib = MagicMock()
    gi_mod.repository = gi_repo

    sugar3_mod = types.ModuleType('sugar3')
    sugar3_dispatch = types.ModuleType('sugar3.dispatch')
    sugar3_dispatch.Signal = _FakeSignal
    sugar3_mod.dispatch = sugar3_dispatch

    for mod_name, mod_obj in (
        ('gi', gi_mod),
        ('gi.repository', gi_repo),
        ('sugar3', sugar3_mod),
        ('sugar3.dispatch', sugar3_dispatch),
    ):
        sys.modules.setdefault(mod_name, mod_obj)
    return True


_ensure_gi_environment()

from jarabe.model import sound as sound_mod  # noqa: E402


def _make_completed_process(returncode=0, stdout='', stderr=''):
    proc = MagicMock()
    proc.returncode = returncode
    proc.stdout = stdout
    proc.stderr = stderr
    return proc


class TestPulseVolume(unittest.TestCase):

    def test_get_volume_stereo_and_locale(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        stdout = (
            'Volume: front-left: 42598 /  65% / -11.24 dB,   '
            'front-right: 42598 /  65% / -11.24 dB\n'
        )
        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process(stdout=stdout)) \
                as run_mock:
            self.assertEqual(vol.get_volume(), 65)

        args, kwargs = run_mock.call_args
        self.assertEqual(args[0], ['pactl', 'get-sink-volume',
                                   '@DEFAULT_SINK@'])
        self.assertEqual(kwargs['env']['LC_ALL'], 'C')

    def test_volume_follows_external_changes_before_falling_back(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        readings = ['Volume: mono: 25%', 'Volume: mono: 60%', None, None]
        with patch.object(vol, '_run_pactl', side_effect=readings) as run:
            self.assertEqual(vol.get_volume(), 25)
            self.assertEqual(vol.get_volume(), 60)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(vol.get_volume(), 60)
            run.assert_called_with('info')

    def test_get_volume_clamped_above_100(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        stdout = 'Volume: mono: 85197 / 130% / 6.84 dB\n'
        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process(stdout=stdout)):
            self.assertEqual(vol.get_volume(), 100)

    def test_get_volume_fallback_older_pulseaudio(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        info_out = (
            'Server Name: pulseaudio\n'
            'Default Sink: alsa_output.pci-0000_00_1f.3.analog-stereo\n'
            'Default Source: alsa_input.pci-0000_00_1f.3.analog-stereo\n'
        )
        list_out = (
            'Sink #0\n'
            '\tState: IDLE\n'
            '\tName: alsa_output.pci-0000_00_1f.3.analog-stereo\n'
            '\tMute: no\n'
            '\tVolume: front-left: 26214 /  40% / -23.88 dB,   '
            'front-right: 26214 /  40% / -23.88 dB\n'
            '\tBase Volume: 65536 / 100% / 0.00 dB\n'
        )
        side_effect = [
            _make_completed_process(returncode=1, stderr='Invalid command'),
            _make_completed_process(stdout=info_out),
            _make_completed_process(stdout=list_out),
        ]
        with patch('jarabe.model.sound.subprocess.run',
                   side_effect=side_effect):
            self.assertEqual(vol.get_volume(), 40)

    def test_get_and_set_mute_source(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SOURCE@', 'source')
        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process(
                       stdout='Mute: yes\n')) as run_mock:
            self.assertTrue(vol.get_mute())
        self.assertEqual(run_mock.call_args[0][0],
                         ['pactl', 'get-source-mute', '@DEFAULT_SOURCE@'])

        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process()) as run_mock:
            vol.set_mute(False)
        self.assertEqual(run_mock.call_args[0][0],
                         ['pactl', 'set-source-mute', '@DEFAULT_SOURCE@', '0'])

    def test_set_volume_clamping(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process()) as run_mock:
            vol.set_volume(150)
            self.assertEqual(run_mock.call_args[0][0],
                             ['pactl', 'set-sink-volume',
                              '@DEFAULT_SINK@', '100%'])
            vol.set_volume(-10)
            self.assertEqual(run_mock.call_args[0][0],
                             ['pactl', 'set-sink-volume',
                              '@DEFAULT_SINK@', '0%'])

    def test_pactl_missing_graceful_fallback(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        with patch('jarabe.model.sound.subprocess.run',
                   side_effect=FileNotFoundError('pactl not found')):
            with self.assertLogs(level='WARNING') as logs:
                vol.set_volume(55)
                self.assertEqual(vol.get_volume(), 55)
                vol.set_mute(True)
                self.assertTrue(vol.get_mute())
            self.assertEqual(len(logs.output), 1)

    def test_pactl_timeout_graceful_fallback(self):
        vol = sound_mod._PulseVolume('@DEFAULT_SINK@', 'sink')
        with patch('jarabe.model.sound.subprocess.run',
                   side_effect=subprocess.TimeoutExpired('pactl', 2)):
            with self.assertLogs(level='WARNING'):
                self.assertEqual(vol.get_volume(), 0)
                self.assertFalse(vol.get_mute())


class TestSoundModels(unittest.TestCase):

    def test_playback_sound_signals_save_and_restore(self):
        playback = sound_mod.PlaybackSound()
        vol_cb = MagicMock()
        mute_cb = MagicMock()
        playback.volume_changed.connect(vol_cb)
        playback.muted_changed.connect(mute_cb)
        mock_settings = MagicMock()
        mock_settings.get_int.return_value = 70

        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process(
                       stdout='Volume: mono: 45875 / 70% / -9.31 dB\n')), \
                patch.object(sound_mod.GLib, 'timeout_add',
                             return_value=42) as timeout_mock, \
                patch.object(sound_mod.GLib, 'source_remove') as remove_mock, \
                patch.object(sound_mod.Gio.Settings, 'new',
                             return_value=mock_settings):
            self.assertEqual(playback.VOLUME_STEP, 10)

            playback.set_volume(70)
            self.assertTrue(vol_cb.called)
            timeout_mock.assert_called_once_with(500, playback.save)

            playback.set_muted(True)
            self.assertTrue(mute_cb.called)
            remove_mock.assert_called_once_with(42)

            self.assertFalse(playback.save())
            mock_settings.set_int.assert_called_with('volume', 70)

            playback.restore()
            mock_settings.get_int.assert_called_with('volume')

    def test_capture_sound_signals_without_save(self):
        capture = sound_mod.CaptureSound()
        vol_cb = MagicMock()
        mute_cb = MagicMock()
        capture.volume_changed.connect(vol_cb)
        capture.muted_changed.connect(mute_cb)
        with patch('jarabe.model.sound.subprocess.run',
                   return_value=_make_completed_process()) as run_mock, \
                patch.object(sound_mod.GLib, 'timeout_add') as timeout_mock:
            capture.set_volume(80)
            capture.set_muted(True)
            vol_cb.assert_called_once()
            mute_cb.assert_called_once()
            timeout_mock.assert_not_called()
            self.assertEqual(
                run_mock.call_args_list[0][0][0],
                ['pactl', 'set-source-volume', '@DEFAULT_SOURCE@', '80%'])
            self.assertEqual(
                run_mock.call_args_list[1][0][0],
                ['pactl', 'set-source-mute', '@DEFAULT_SOURCE@', '1'])

    def test_module_singletons_independent(self):
        self.assertIsInstance(sound_mod.sound, sound_mod.PlaybackSound)
        self.assertIsInstance(sound_mod.capture_sound, sound_mod.CaptureSound)
        self.assertIsNot(sound_mod.sound.volume_changed,
                         sound_mod.capture_sound.volume_changed)
