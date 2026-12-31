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
import sys
import types
import unittest
from unittest import mock


_HTTPRANGE_PATH = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        '..', 'src', 'jarabe', 'util', 'httprange.py'
    )
)


class _FakeResult:
    def __init__(self, data):
        self._data = data

    def get_data(self):
        return self._data


class _FakeDownloader:
    instances = []
    size_value = 10
    download_data = b''

    def __init__(self, url):
        self.url = url
        self.callback = None
        self.calls = []
        self.__class__.instances.append(self)

    def connect(self, signal, callback):
        if signal == 'complete':
            self.callback = callback

    def get_size(self):
        self.calls.append(('get_size', {}))
        self.callback(self, self.__class__.size_value)

    def download(self, **kwargs):
        self.calls.append(('download', kwargs))
        self.callback(self, _FakeResult(self.__class__.download_data))


def _load_httprange_module():
    """Load httprange.py using temporary stubs when GI is absent."""
    gi_repo = types.ModuleType('gi.repository')
    gi_repo.Gtk = types.SimpleNamespace(main_iteration=lambda: None)

    downloader_mod = types.ModuleType('jarabe.util.downloader')
    downloader_mod.Downloader = _FakeDownloader

    stubs = {
        'gi': types.ModuleType('gi'),
        'gi.repository': gi_repo,
        'jarabe': types.ModuleType('jarabe'),
        'jarabe.util': types.ModuleType('jarabe.util'),
        'jarabe.util.downloader': downloader_mod,
    }

    with mock.patch.dict(sys.modules, stubs):
        spec = importlib.util.spec_from_file_location(
            '_test_httprange_module', _HTTPRANGE_PATH
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


class TestHttpRangeFileObject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = _load_httprange_module()

    def setUp(self):
        _FakeDownloader.instances = []
        _FakeDownloader.size_value = 10
        _FakeDownloader.download_data = b''

    def _download_calls(self):
        return [
            kwargs
            for inst in _FakeDownloader.instances
            for method, kwargs in inst.calls
            if method == 'download'
        ]

    def test_read_zero_returns_empty_without_download(self):
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(3)

        result = fd.read(0)

        self.assertEqual(result, b'')
        self.assertEqual(fd.tell(), 3)
        self.assertEqual(_FakeDownloader.instances, [])

    def test_read_no_args_at_eof(self):
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(10)

        result = fd.read()

        self.assertEqual(result, b'')
        self.assertEqual(fd.tell(), 10)
        self.assertEqual(self._download_calls(), [])

    def test_read_negative_at_eof(self):
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(10)

        result = fd.read(-1)

        self.assertEqual(result, b'')
        self.assertEqual(fd.tell(), 10)
        self.assertEqual(self._download_calls(), [])

    def test_read_positive_at_eof(self):
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(10)

        result = fd.read(10)

        self.assertEqual(result, b'')
        self.assertEqual(fd.tell(), 10)
        self.assertEqual(self._download_calls(), [])

    def test_read_beyond_eof_no_inverted_range(self):
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(15)

        self.assertEqual(fd.read(-1), b'')
        self.assertEqual(fd.read(5), b'')
        self.assertEqual(fd.tell(), 15)
        self.assertEqual(self._download_calls(), [])

    def test_read_extending_beyond_eof(self):
        _FakeDownloader.download_data = b'ij'
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(8)

        result = fd.read(5)

        self.assertEqual(result, b'ij')
        self.assertEqual(fd.tell(), 10)
        self.assertEqual(self._download_calls(), [{'start': 8, 'end': 12}])

    def test_normal_read_positive(self):
        _FakeDownloader.download_data = b'hello'
        fd = self.module.open('http://example.com/file.xo')

        result = fd.read(5)

        self.assertEqual(result, b'hello')
        self.assertEqual(fd.tell(), 5)
        self.assertEqual(self._download_calls(), [{'start': 0, 'end': 4}])

    def test_normal_read_negative(self):
        _FakeDownloader.download_data = b'world'
        fd = self.module.open('http://example.com/file.xo')
        fd.seek(5)

        result = fd.read(-1)

        self.assertEqual(result, b'world')
        self.assertEqual(fd.tell(), 10)
        self.assertEqual(self._download_calls(), [{'start': 5, 'end': 9}])


if __name__ == '__main__':
    unittest.main()
