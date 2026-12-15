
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

import unittest

from jarabe.util.normalize import normalize_string


class TestNormalizeString(unittest.TestCase):
    def test_removes_accents(self):
        self.assertEqual(normalize_string(u'Ábaco'), 'abaco')

    def test_normalizes_accents_in_names(self):
        self.assertEqual(normalize_string(u'Mónica Viñao'), 'monica vinao')

    def test_preserves_devanagari_vowel_signs(self):
        self.assertEqual(normalize_string(u'कि'), u'कि')

    def test_preserves_arabic_diacritics(self):
        self.assertEqual(normalize_string(u'بَ'), u'بَ')

    def test_handles_mixed_scripts(self):
        self.assertEqual(normalize_string(u'Áकि'), u'aकि')


if __name__ == '__main__':
    unittest.main()
