# Copyright (C) 2013, One Laptop per Child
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

import shutil
import tempfile
import unittest
import os
import zipfile

from jarabe.model import bundleregistry
from sugar3.bundle.helpers import bundle_from_archive
from sugar3.graphics.icon import _IconBuffer

tests_dir = os.getcwd()
data_dir = os.path.join(tests_dir, "data")
base_dir = os.path.dirname(tests_dir)

os.environ["SUGAR_MIME_DEFAULTS"] = \
    os.path.join(base_dir, "data", "mime.defaults")


class TestBundleRegistry(unittest.TestCase):
    def setUp(self):
        activities_path = tempfile.mkdtemp()
        library_path = tempfile.mkdtemp()
        os.environ['SUGAR_ACTIVITIES_PATH'] = activities_path
        os.environ['SUGAR_LIBRARY_PATH'] = library_path

    def tearDown(self):
        activities_path = os.environ.pop('SUGAR_ACTIVITIES_PATH', None)
        if activities_path:
            shutil.rmtree(activities_path)

        library_path = os.environ.pop('SUGAR_LIBRARY_PATH', None)
        if library_path:
            shutil.rmtree(library_path)

    def test_install_content(self):
        registry = bundleregistry.get_registry()
        bundle = bundle_from_archive(os.path.join(data_dir, 'sample-1.xol'))
        registry.install(bundle)
        installed_bundle = registry.get_bundle("org.sugarlabs.samplecontent")
        self.assertIsNotNone(installed_bundle)

    def test_install_activity(self):
        registry = bundleregistry.get_registry()
        bundle = bundle_from_archive(os.path.join(data_dir, 'activity-1.xo'))
        registry.install(bundle)
        installed_bundle = registry.get_bundle("org.sugarlabs.MyActivity")
        self.assertIsNotNone(installed_bundle)

    def test_upgrade_invalidates_icon_cache(self):
        def make_xo(path, version, svg_shape):
            info = (
                "[Activity]\n"
                "name = CacheTest\n"
                "activity_version = %s\n"
                "bundle_id = org.sugarlabs.CacheTest\n"
                "exec = sugar-activity3 test.TestActivity\n"
                "icon = activity-cachetest\n"
                "license = GPLv2+\n"
            ) % version
            svg = (
                '<?xml version="1.0" ?>'
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'width="55px" height="55px" viewBox="0 0 55 55">'
                '%s</svg>'
            ) % svg_shape
            with zipfile.ZipFile(path, 'w') as zf:
                zf.writestr('CacheTest.activity/activity/activity.info', info)
                zf.writestr(
                    'CacheTest.activity/activity/activity-cachetest.svg', svg)

        tmp_dir = tempfile.mkdtemp()
        try:
            xo_v1 = os.path.join(tmp_dir, 'CacheTest-1.xo')
            xo_v2 = os.path.join(tmp_dir, 'CacheTest-2.xo')
            make_xo(xo_v1, '1', '<circle cx="27" cy="27" r="20" fill="#000"/>')
            make_xo(xo_v2, '2', '<rect x="5" y="5" width="45" height="45" '
                                'fill="#000"/>')

            registry = bundleregistry.get_registry()
            registry.install(bundle_from_archive(xo_v1))
            bundle_v1 = registry.get_bundle('org.sugarlabs.CacheTest')
            self.assertIsNotNone(bundle_v1)

            icon_path = bundle_v1.get_icon()
            buf = _IconBuffer()
            buf.file_name = icon_path
            buf.width = 55
            buf.height = 55
            buf.cache = True
            surface_v1 = buf.get_surface()
            self.assertIsNotNone(surface_v1)
            data_v1 = bytes(surface_v1.get_data())

            registry.install(bundle_from_archive(xo_v2))
            bundle_v2 = registry.get_bundle('org.sugarlabs.CacheTest')
            self.assertEqual(bundle_v2.get_activity_version(), '2')
            self.assertEqual(bundle_v2.get_icon(), icon_path)

            surface_v2 = buf.get_surface()
            self.assertIsNotNone(surface_v2)
            data_v2 = bytes(surface_v2.get_data())
            self.assertNotEqual(data_v1, data_v2)
        finally:
            shutil.rmtree(tmp_dir)
