import io
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

from jarabe.util import httprange


class TestHttpRangeFile(unittest.TestCase):
    def setUp(self):
        self.file = httprange.open('https://example.test/activity.xo')
        download = patch.object(self.file, '_do_download',
                                side_effect=self._serve_request)
        self.download = download.start()
        self.addCleanup(download.stop)

    def _serve_request(self, method, start=None, end=None):
        if method == 'get_size':
            self.file._result = len(self.data)
        else:
            self.assertLessEqual(start, end)
            self.assertLess(end, len(self.data))
            self.file._result = SimpleNamespace(
                get_data=lambda: self.data[start:end + 1])

    def test_empty_reads_at_eof_make_no_request(self):
        self.data = b'hello'
        self.assertEqual(b'', self.file.read(0))
        self.download.assert_not_called()

        self.assertEqual(4, self.file.seek(-1, os.SEEK_END))
        self.assertEqual(b'o', self.file.read(5))
        self.assertEqual(5, self.file.tell())
        self.download.reset_mock()
        self.assertEqual(b'', self.file.read(1))
        self.assertEqual(b'', self.file.read())
        self.download.assert_not_called()

    def test_zip_members_can_be_read_from_the_range_file(self):
        archive = io.BytesIO()
        with ZipFile(archive, 'w') as zipped:
            zipped.comment = b'Archive with a comment'
            zipped.writestr('Bundle/activity/activity.info', '[Activity]')
        self.data = archive.getvalue()

        with ZipFile(self.file) as zipped:
            self.assertEqual(b'[Activity]', zipped.read(
                'Bundle/activity/activity.info'))

    def test_invalid_offset_preserves_the_previous_position(self):
        self.file.seek(4)
        with self.assertRaises(OSError):
            self.file.seek(-5, os.SEEK_CUR)
        self.assertEqual(4, self.file.tell())

    def test_truncated_zip_reports_a_bad_archive(self):
        self.data = b'short'
        with self.assertRaises(BadZipFile):
            ZipFile(self.file)
