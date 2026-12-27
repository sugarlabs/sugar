# Copyright (C) 2006-2008 Red Hat, Inc.
# Copyright (C) 2014 Emil Dudev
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

import logging
import os
import re
import subprocess

from gi.repository import Gio
from gi.repository import GLib

from sugar3 import dispatch


_DEFAULT_SINK = '@DEFAULT_SINK@'
_DEFAULT_SOURCE = '@DEFAULT_SOURCE@'
_PACTL_TIMEOUT = 2
_SAVE_TIMEOUT = 500


class _PulseVolume(object):
    """Volume and mute backend using PulseAudio / PipeWire (pactl)."""

    def __init__(self, target, device_type):
        self._target = target
        self._device_type = device_type
        self._cached_volume = 0
        self._cached_mute = False
        self._warned = False

    def _warn_once(self, message, *args):
        if not self._warned:
            logging.warning(message, *args)
            self._warned = True

    def _run_pactl(self, *args):
        # Force C locale so pactl output labels ("Volume:", "Mute:") are not
        # translated across localized Sugar sessions.
        env = os.environ.copy()
        env['LC_ALL'] = 'C'
        try:
            proc = subprocess.run(
                ['pactl'] + list(args),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                env=env,
                timeout=_PACTL_TIMEOUT)
        except (OSError, subprocess.SubprocessError) as err:
            self._warn_once(
                'PulseAudio control via pactl unavailable (%s)', err)
            return None

        if proc.returncode != 0:
            logging.debug(
                'pactl %s failed (%d): %s',
                ' '.join(args), proc.returncode, proc.stderr.strip())
            return None
        return proc.stdout

    def _get_default_device_name(self):
        # This fallback is for pactl versions before 15.0, which also
        # lack get-default-sink and get-default-source.
        info = self._run_pactl('info')
        if not info:
            return None
        prefix = 'Default %s:' % self._device_type.capitalize()
        for line in info.splitlines():
            if line.startswith(prefix):
                return line.split(':', 1)[1].strip()
        return None

    def _get_list_block(self):
        """Fallback for PulseAudio < 15.0 lacking get-sink/source-*."""
        default_name = self._get_default_device_name()
        if not default_name:
            return None
        listing = self._run_pactl('list', self._device_type + 's')
        if not listing:
            return None

        header = '%s #' % self._device_type.capitalize()
        for block in listing.split(header):
            for line in block.splitlines():
                if line.strip() == 'Name: %s' % default_name:
                    return block
        return None

    def get_volume(self):
        output = self._run_pactl(
            'get-%s-volume' % self._device_type, self._target)
        if output is None:
            output = self._get_list_block()
        if output is not None:
            for line in output.splitlines():
                stripped = line.strip()
                if stripped.startswith('Volume:'):
                    matches = re.findall(r'(\d+)%', stripped)
                    if matches:
                        avg = round(
                            sum(int(m) for m in matches) / len(matches))
                        self._cached_volume = max(0, min(100, avg))
                        return self._cached_volume
        return self._cached_volume

    def set_volume(self, new_volume):
        clamped = max(0, min(100, int(round(new_volume))))
        self._cached_volume = clamped
        self._run_pactl(
            'set-%s-volume' % self._device_type,
            self._target,
            '%d%%' % clamped)

    def get_mute(self):
        output = self._run_pactl(
            'get-%s-mute' % self._device_type, self._target)
        if output is None:
            output = self._get_list_block()
        if output is not None:
            for line in output.splitlines():
                stripped = line.strip()
                if stripped.startswith('Mute:'):
                    self._cached_mute = 'yes' in stripped.lower()
                    return self._cached_mute
        return self._cached_mute

    def set_mute(self, new_state):
        muted = bool(new_state)
        self._cached_mute = muted
        self._run_pactl(
            'set-%s-mute' % self._device_type,
            self._target,
            '1' if muted else '0')


class _BaseSound(object):

    def __init__(self, target, device_type):
        self._volume = _PulseVolume(target, device_type)
        self.muted_changed = dispatch.Signal()
        self.volume_changed = dispatch.Signal()

    def get_muted(self):
        return self._volume.get_mute()

    def get_volume(self):
        return self._volume.get_volume()

    def set_volume(self, new_volume):
        self._volume.set_volume(new_volume)
        self.volume_changed.send(None)

    def set_muted(self, new_state):
        self._volume.set_mute(new_state)
        self.muted_changed.send(None)


class PlaybackSound(_BaseSound):

    VOLUME_STEP = 10

    def __init__(self):
        super().__init__(_DEFAULT_SINK, 'sink')
        self._save_timeout_id = -1

    def _schedule_save(self):
        if self._save_timeout_id != -1:
            GLib.source_remove(self._save_timeout_id)
        self._save_timeout_id = GLib.timeout_add(_SAVE_TIMEOUT, self.save)

    def set_volume(self, new_volume):
        super().set_volume(new_volume)
        self._schedule_save()

    def set_muted(self, new_state):
        super().set_muted(new_state)
        self._schedule_save()

    def save(self):
        self._save_timeout_id = -1
        settings = Gio.Settings.new('org.sugarlabs.sound')
        settings.set_int('volume', self.get_volume())
        return False

    def restore(self):
        settings = Gio.Settings.new('org.sugarlabs.sound')
        self.set_volume(settings.get_int('volume'))


class CaptureSound(_BaseSound):

    def __init__(self):
        super().__init__(_DEFAULT_SOURCE, 'source')


sound = PlaybackSound()
capture_sound = CaptureSound()
