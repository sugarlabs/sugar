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

import importlib.util
import os
import signal
import sys
import types
import unittest
from unittest import mock


_PALETTES_PATH = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        '..', 'src', 'jarabe', 'view', 'palettes.py'
    )
)


def _load_palettes_module():
    """Load palettes.py using temporary stubs when GI/Sugar are absent."""
    glib = types.SimpleNamespace(timeout_add=mock.MagicMock())
    gi_repo = types.ModuleType('gi.repository')
    gi_repo.Gdk = mock.MagicMock()
    gi_repo.Gtk = mock.MagicMock()
    gi_repo.GObject = mock.MagicMock()
    gi_repo.GLib = glib

    palette_mod = types.ModuleType('sugar3.graphics.palette')
    palette_mod.Palette = type('Palette', (), {})

    palettemenu_mod = types.ModuleType('sugar3.graphics.palettemenu')
    palettemenu_mod.PaletteMenuBox = type('PaletteMenuBox', (), {})
    palettemenu_mod.PaletteMenuItem = type('PaletteMenuItem', (), {})
    palettemenu_mod.PaletteMenuItemSeparator = type(
        'PaletteMenuItemSeparator', (), {}
    )

    icon_mod = types.ModuleType('sugar3.graphics.icon')
    icon_mod.Icon = type('Icon', (), {})

    xocolor_mod = types.ModuleType('sugar3.graphics.xocolor')
    xocolor_mod.XoColor = type('XoColor', (), {})

    i18n_mod = types.ModuleType('sugar3.activity.i18n')
    i18n_mod.pgettext = lambda ctx, msg: msg

    sugar3_mod = types.ModuleType('sugar3')
    sugar3_mod.env = mock.MagicMock()
    sugar3_mod.profile = mock.MagicMock()

    sugar3_graphics = types.ModuleType('sugar3.graphics')
    sugar3_graphics.style = mock.MagicMock()

    viewsource_mod = types.ModuleType('jarabe.view.viewsource')
    viewsource_mod.setup_view_source = mock.MagicMock()

    viewhelp_mod = types.ModuleType('jarabe.view.viewhelp')
    viewhelp_mod.setup_view_help = mock.MagicMock()
    viewhelp_mod.should_show_view_help = mock.MagicMock()

    jarabe_model = types.ModuleType('jarabe.model')
    jarabe_model.shell = mock.MagicMock()

    jarabe_journal = types.ModuleType('jarabe.journal')
    jarabe_journal.misc = mock.MagicMock()

    stubs = {
        'gi': types.ModuleType('gi'),
        'gi.repository': gi_repo,
        'sugar3': sugar3_mod,
        'sugar3.activity': types.ModuleType('sugar3.activity'),
        'sugar3.activity.i18n': i18n_mod,
        'sugar3.graphics': sugar3_graphics,
        'sugar3.graphics.icon': icon_mod,
        'sugar3.graphics.palette': palette_mod,
        'sugar3.graphics.palettemenu': palettemenu_mod,
        'sugar3.graphics.xocolor': xocolor_mod,
        'jarabe': types.ModuleType('jarabe'),
        'jarabe.journal': jarabe_journal,
        'jarabe.model': jarabe_model,
        'jarabe.view': types.ModuleType('jarabe.view'),
        'jarabe.view.viewsource': viewsource_mod,
        'jarabe.view.viewhelp': viewhelp_mod,
    }

    with mock.patch.dict(sys.modules, stubs):
        spec = importlib.util.spec_from_file_location(
            '_test_palettes_module', _PALETTES_PATH
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module, glib


class TestCurrentActivityPaletteKill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, cls.glib = _load_palettes_module()

    def setUp(self):
        self.glib.timeout_add.reset_mock()

    def _make_palette(self, pid):
        palette = object.__new__(self.module.CurrentActivityPalette)
        palette._home_activity = mock.MagicMock()
        palette._home_activity.get_pid.return_value = pid
        palette.emit = mock.MagicMock()
        return palette

    def test_stop_schedules_kill_timers_for_valid_pid(self):
        palette = self._make_palette(12345)

        palette._CurrentActivityPalette__stop_activate_cb(None)

        palette._home_activity.stop.assert_called_once_with()
        self.assertEqual(self.glib.timeout_add.call_count, 2)
        first, second = self.glib.timeout_add.call_args_list
        self.assertEqual(
            first.args,
            (3000, palette._CurrentActivityPalette__kill_cb,
             12345, signal.SIGTERM),
        )
        self.assertEqual(
            second.args,
            (4500, palette._CurrentActivityPalette__kill_cb,
             12345, signal.SIGKILL),
        )
        palette.emit.assert_called_once_with('done')

    def test_stop_skips_kill_timers_for_invalid_pid(self):
        for invalid_pid in (None, 0, -1):
            with self.subTest(pid=invalid_pid):
                self.glib.timeout_add.reset_mock()
                palette = self._make_palette(invalid_pid)

                palette._CurrentActivityPalette__stop_activate_cb(None)

                palette._home_activity.stop.assert_called_once_with()
                self.glib.timeout_add.assert_not_called()
                palette.emit.assert_called_once_with('done')

    def test_kill_cb_ignores_process_lookup_error(self):
        palette = self._make_palette(12345)
        with mock.patch.object(
            self.module.os, 'kill', side_effect=ProcessLookupError
        ) as kill_mock:
            result = palette._CurrentActivityPalette__kill_cb(
                12345, signal.SIGTERM
            )

        kill_mock.assert_called_once_with(12345, signal.SIGTERM)
        self.assertFalse(result)

    def test_kill_cb_propagates_unexpected_error(self):
        palette = self._make_palette(12345)
        with mock.patch.object(
            self.module.os, 'kill', side_effect=PermissionError('denied')
        ):
            with self.assertRaises(PermissionError):
                palette._CurrentActivityPalette__kill_cb(
                    12345, signal.SIGTERM
                )

    def test_kill_cb_returns_false_on_success(self):
        palette = self._make_palette(12345)
        with mock.patch.object(self.module.os, 'kill') as kill_mock:
            result = palette._CurrentActivityPalette__kill_cb(
                12345, signal.SIGTERM
            )

        kill_mock.assert_called_once_with(12345, signal.SIGTERM)
        self.assertFalse(result)


if __name__ == '__main__':
    unittest.main()
