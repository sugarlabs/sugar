import io
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from jarabe.controlpanel import cmd


class TestControlPanelHelp(unittest.TestCase):
    def test_standalone_help_does_not_load_extensions(self):
        with patch.object(sys, 'argv', ['sugar-control-panel', '-h']), \
                patch.object(cmd, 'cmd_help') as help_message, \
                patch.object(cmd, 'load_modules') as load_modules:
            cmd.main()

        help_message.assert_called_once_with()
        load_modules.assert_not_called()

    def test_help_for_a_specific_setting(self):
        def set_timezone():
            """Set the timezone."""

        extensions = [SimpleNamespace(set_timezone=set_timezone)]
        with patch.object(sys, 'argv', ['sugar-control-panel', '-h', 'timezone']), \
                patch.object(cmd, 'load_modules', return_value=extensions), \
                redirect_stdout(io.StringIO()) as output:
            cmd.main()

        self.assertEqual('Set the timezone.\n', output.getvalue())

    def test_missing_key_is_a_usage_error(self):
        with patch.object(sys, 'argv', ['sugar-control-panel', '-g']), \
                patch.object(cmd, 'cmd_help'):
            with self.assertRaises(SystemExit) as error:
                cmd.main()

        self.assertEqual(2, error.exception.code)
