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

    class _FakeGObjectBase(object):
        def __init__(self, *args, **kwargs):
            pass

        def connect(self, *args, **kwargs):
            return 1

        def disconnect(self, *args, **kwargs):
            pass

        def emit(self, *args, **kwargs):
            pass

        def add_events(self, *args, **kwargs):
            pass

        def set_type_hint(self, *args, **kwargs):
            pass

        def set_decorated(self, *args, **kwargs):
            pass

        def set_position(self, *args, **kwargs):
            pass

        def set_border_width(self, *args, **kwargs):
            pass

        def set_has_resize_grip(self, *args, **kwargs):
            pass

        def add(self, *args, **kwargs):
            pass

        def set_size_request(self, *args, **kwargs):
            pass

    class _FakeSignal(object):
        def __init__(self):
            self.send = MagicMock()

    gi_mod = types.ModuleType('gi')
    gi_mod.require_version = MagicMock()
    gi_repo = types.ModuleType('gi.repository')

    for name in ('Gio', 'GLib', 'Gst', 'Gdk', 'GdkX11', 'SugarExt', 'Wnck'):
        setattr(gi_repo, name, MagicMock())

    gobject_mod = MagicMock()
    gobject_mod.GObject = _FakeGObjectBase
    gobject_mod.SignalFlags.RUN_FIRST = 1
    gobject_mod.SignalFlags.RUN_LAST = 2
    gi_repo.GObject = gobject_mod

    gtk_mod = MagicMock()
    gtk_mod.Window = _FakeGObjectBase
    gi_repo.Gtk = gtk_mod

    gi_mod.repository = gi_repo

    sugar3_mod = types.ModuleType('sugar3')
    sugar3_mod.logger = MagicMock()
    sugar3_mod.env = MagicMock()
    sugar3_mod.profile = MagicMock()
    sugar3_mod.dispatch = MagicMock()
    sugar3_mod.dispatch.Signal = _FakeSignal
    sugar3_graphics = MagicMock()
    sugar3_graphics.style.GRID_CELL_SIZE = 75
    sugar3_graphics.style.LINE_WIDTH = 2
    sugar3_mod.graphics = sugar3_graphics

    dbus_mod = types.ModuleType('dbus')
    dbus_mod.SessionBus = MagicMock()
    dbus_mod.DBusException = Exception
    dbus_mainloop = types.ModuleType('dbus.mainloop')
    dbus_glib = types.ModuleType('dbus.mainloop.glib')
    dbus_glib.DBusGMainLoop = MagicMock()

    jarabe_config = types.ModuleType('jarabe.config')
    jarabe_config.version = '0.122'
    jarabe_config.locale_path = '/tmp'
    jarabe_config.ext_path = '/tmp'
    jarabe_config.data_path = '/tmp'

    stubs = {
        'gi': gi_mod,
        'gi.repository': gi_repo,
        'sugar3': sugar3_mod,
        'sugar3.logger': sugar3_mod.logger,
        'sugar3.env': sugar3_mod.env,
        'sugar3.profile': sugar3_mod.profile,
        'sugar3.dispatch': sugar3_mod.dispatch,
        'sugar3.graphics': sugar3_graphics,
        'sugar3.graphics.style': sugar3_graphics.style,
        'sugar3.graphics.toolbutton': sugar3_graphics.toolbutton,
        'sugar3.graphics.objectchooser': sugar3_graphics.objectchooser,
        'dbus': dbus_mod,
        'dbus.mainloop': dbus_mainloop,
        'dbus.mainloop.glib': dbus_glib,
        'jarabe.config': jarabe_config,
        'jarabe.model.session': MagicMock(),
        'jarabe.model.update': MagicMock(),
        'jarabe.model.screen': MagicMock(),
        'jarabe.model.notifications': MagicMock(),
        'jarabe.model.filetransfer': MagicMock(),
        'jarabe.model.keyboard': MagicMock(),
        'jarabe.model.sound': MagicMock(),
        'jarabe.model.brightness': MagicMock(),
        'jarabe.model.bundleregistry': MagicMock(),
        'jarabe.view': MagicMock(),
        'jarabe.view.keyhandler': MagicMock(),
        'jarabe.view.gesturehandler': MagicMock(),
        'jarabe.view.cursortracker': MagicMock(),
        'jarabe.view.launcher': MagicMock(),
        'jarabe.view.service': MagicMock(),
        'jarabe.journal.journalactivity': MagicMock(),
        'jarabe.journal.listview': MagicMock(),
        'jarabe.journal.listmodel': MagicMock(),
        'jarabe.journal.journaltoolbox': MagicMock(),
        'jarabe.journal.volumestoolbar': MagicMock(),
        'jarabe.journal.iconview': MagicMock(),
        'jarabe.desktop': MagicMock(),
        'jarabe.desktop.homewindow': MagicMock(),
        'jarabe.intro': MagicMock(),
        'jarabe.intro.window': MagicMock(),
        'jarabe.frame.framewindow': MagicMock(),
        'jarabe.frame.frame': MagicMock(),
        'jarabe.apisocket': MagicMock(),
        'jarabe.testrunner': MagicMock(),
    }
    for mod_name, mod_obj in stubs.items():
        sys.modules.setdefault(mod_name, mod_obj)
    return True


_USING_STUBS = _ensure_gi_environment()

from gi.repository import Gtk  # noqa: E402
from jarabe import main as jarabe_main  # noqa: E402
from jarabe.frame.eventarea import EventArea  # noqa: E402
from jarabe.journal.objectchooser import ObjectChooser  # noqa: E402
from jarabe.model.shell import ShellModel  # noqa: E402


class TestMainWindowManagerWnck(unittest.TestCase):

    def setUp(self):
        self._orig_wm_started = jarabe_main._window_manager_started
        self._orig_starting_desktop = jarabe_main._starting_desktop
        self._orig_metacity_proc = jarabe_main._metacity_process

    def tearDown(self):
        jarabe_main._window_manager_started = self._orig_wm_started
        jarabe_main._starting_desktop = self._orig_starting_desktop
        jarabe_main._metacity_process = self._orig_metacity_proc

    def test_start_window_manager_wayland_none_screen(self):
        jarabe_main._window_manager_started = False
        jarabe_main._metacity_process = None
        mock_settings = MagicMock()

        with patch.object(jarabe_main.Gio.Settings, 'new',
                          return_value=mock_settings), \
                patch.object(jarabe_main.Wnck.Screen, 'get_default',
                             return_value=None), \
                patch.object(jarabe_main, '_restart_window_manager') \
                as restart_mock:
            with self.assertLogs(level='WARNING') as logs:
                jarabe_main._start_window_manager()

            restart_mock.assert_not_called()
            self.assertTrue(jarabe_main._window_manager_started)
            self.assertTrue(any('Wayland' in msg for msg in logs.output))

            jarabe_main._stop_window_manager()
            jarabe_main._check_for_window_manager(None)

    def test_begin_desktop_startup_completes_when_wm_ready(self):
        jarabe_main._window_manager_started = True
        jarabe_main._starting_desktop = False

        with patch.object(jarabe_main, 'UIService'), \
                patch.object(jarabe_main, 'get_session_manager'), \
                patch.object(jarabe_main.homewindow, 'get_instance'), \
                patch.object(jarabe_main, '_complete_desktop_startup') \
                as complete_mock:
            jarabe_main._begin_desktop_startup()
            complete_mock.assert_called_once()

    def test_start_window_manager_x11_valid_screen(self):
        jarabe_main._window_manager_started = False
        mock_settings = MagicMock()
        mock_screen = MagicMock()
        mock_screen.get_window_manager_name.return_value = 'Metacity'

        with patch.object(jarabe_main.Gio.Settings, 'new',
                          return_value=mock_settings), \
                patch.object(jarabe_main.Wnck.Screen, 'get_default',
                             return_value=mock_screen), \
                patch.object(jarabe_main, '_restart_window_manager') \
                as restart_mock, \
                patch.object(jarabe_main, 'setup_window_manager') \
                as setup_wm_mock:
            jarabe_main._start_window_manager()

            wm_cb = getattr(jarabe_main, '__window_manager_changed_cb')
            restart_mock.assert_called_once()
            mock_screen.connect.assert_called_once_with(
                'window-manager-changed', wm_cb)
            mock_screen.disconnect_by_func.assert_called_once_with(wm_cb)
            setup_wm_mock.assert_called_once()
            self.assertTrue(jarabe_main._window_manager_started)


class TestShellModelWnck(unittest.TestCase):

    def test_shell_model_wayland_none_screen(self):
        mock_settings = MagicMock()
        with patch('jarabe.model.shell.Gio.Settings.new',
                   return_value=mock_settings), \
                patch('jarabe.model.shell.Wnck.Screen.get_default',
                      return_value=None):
            with self.assertLogs(level='WARNING') as logs:
                model = ShellModel()

            self.assertIsNone(model._screen)
            self.assertTrue(any('Wayland' in msg for msg in logs.output))

            model.set_zoom_level(ShellModel.ZOOM_MESH)
            model.set_zoom_level(ShellModel.ZOOM_ACTIVITY)

            activity = MagicMock()
            model._activities.append(activity)
            model._active_activity = activity
            with self.assertLogs(level='ERROR'):
                model._remove_activity(activity)
            self.assertIsNone(model._active_activity)
            self.assertNotIn(activity, model._activities)

    def test_shell_model_x11_valid_screen(self):
        mock_settings = MagicMock()
        mock_screen = MagicMock()
        mock_screen.get_windows_stacked.return_value = []

        with patch('jarabe.model.shell.Gio.Settings.new',
                   return_value=mock_settings), \
                patch('jarabe.model.shell.Wnck.Screen.get_default',
                      return_value=mock_screen):
            model = ShellModel()

            self.assertEqual(mock_screen.connect.call_count, 3)
            mock_screen.toggle_showing_desktop.assert_called_with(True)

            model.set_zoom_level(ShellModel.ZOOM_MESH)
            mock_screen.toggle_showing_desktop.assert_called_with(True)

            activity = MagicMock()
            model._activities.append(activity)
            model._active_activity = activity
            with self.assertLogs(level='ERROR'):
                model._remove_activity(activity)
            mock_screen.get_windows_stacked.assert_called_once()


class TestEventAreaWnck(unittest.TestCase):

    def _make_settings(self):
        settings = MagicMock()
        settings.get_int.return_value = 10
        return settings

    def test_eventarea_wayland_none_screen(self):
        settings = self._make_settings()
        with patch('jarabe.frame.eventarea.Wnck.Screen.get_default',
                   return_value=None), \
                patch.object(EventArea, '_box', return_value=MagicMock()), \
                patch.object(EventArea, '_settings_changed_cb'):
            with self.assertLogs(level='WARNING') as logs:
                area = EventArea(settings)
            self.assertIsNotNone(area)
            self.assertTrue(any('Wayland' in msg for msg in logs.output))

    def test_eventarea_x11_valid_screen(self):
        settings = self._make_settings()
        mock_screen = MagicMock()
        with patch('jarabe.frame.eventarea.Wnck.Screen.get_default',
                   return_value=mock_screen), \
                patch.object(EventArea, '_box', return_value=MagicMock()), \
                patch.object(EventArea, '_settings_changed_cb'):
            area = EventArea(settings)
            mock_screen.connect.assert_called_once_with(
                'window-stacking-changed', area._window_stacking_changed_cb)


class TestObjectChooserWnck(unittest.TestCase):

    def test_objectchooser_wayland_none_screen(self):
        parent = MagicMock()
        with patch('jarabe.journal.objectchooser.Wnck.Screen.get_default',
                   return_value=None), \
                patch('jarabe.journal.objectchooser.TitleBox'), \
                patch('jarabe.journal.objectchooser.Gtk.HSeparator'), \
                patch('jarabe.journal.objectchooser.MainToolbox'), \
                patch('jarabe.journal.objectchooser.ChooserListView'), \
                patch('jarabe.journal.objectchooser.Gdk.Screen.width',
                      return_value=1366), \
                patch('jarabe.journal.objectchooser.Gdk.Screen.height',
                      return_value=768), \
                patch.object(Gtk.Window, '__init__', return_value=None):
            with self.assertLogs(level='WARNING') as logs:
                chooser = ObjectChooser(parent=parent)
            self.assertIsNotNone(chooser)
            self.assertTrue(any('Wayland' in msg for msg in logs.output))

    def test_objectchooser_x11_valid_screen(self):
        parent = MagicMock()
        mock_screen = MagicMock()
        with patch('jarabe.journal.objectchooser.Wnck.Screen.get_default',
                   return_value=mock_screen), \
                patch('jarabe.journal.objectchooser.TitleBox'), \
                patch('jarabe.journal.objectchooser.Gtk.HSeparator'), \
                patch('jarabe.journal.objectchooser.MainToolbox'), \
                patch('jarabe.journal.objectchooser.ChooserListView'), \
                patch('jarabe.journal.objectchooser.Gdk.Screen.width',
                      return_value=1366), \
                patch('jarabe.journal.objectchooser.Gdk.Screen.height',
                      return_value=768), \
                patch.object(Gtk.Window, '__init__', return_value=None):
            chooser = ObjectChooser(parent=parent)
            mock_screen.connect.assert_called_once_with(
                'window-closed',
                chooser._ObjectChooser__window_closed_cb,
                parent)
