# Copyright (C) 2027, Sugar Labs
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

from jarabe.journal.model import InplaceResultSet


class InplaceResultSetRegexTest(unittest.TestCase):

    def get_regex(self, query_text):
        """Build the production InplaceResultSet and return its regex."""
        result_set = InplaceResultSet({'query': query_text}, 100, '/tmp')
        return result_set._regex

    def test_bracket_query(self):
        regex = self.get_regex('[1')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('[1'))

    def test_parenthesis_query(self):
        regex = self.get_regex('(draft')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('(draft'))

    def test_dot_is_literal(self):
        regex = self.get_regex('a.b')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('a.b'))
        self.assertFalse(regex.search('axb'))

    def test_multiword_and(self):
        regex = self.get_regex('one two')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('one two'))
        # terms may appear in either order
        self.assertTrue(regex.search('two one'))

    def test_multiword_and_positions(self):
        regex = self.get_regex('alpha beta gamma')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('gamma alpha beta'))
        self.assertTrue(regex.search('beta gamma alpha'))
        # a missing term must not match
        self.assertFalse(regex.search('alpha gamma'))

    def test_case_insensitive(self):
        regex = self.get_regex('HELLO')
        self.assertIsNotNone(regex)
        self.assertTrue(regex.search('hello'))
        self.assertTrue(regex.search('Hello'))
        self.assertTrue(regex.search('HELLO'))

if __name__ == '__main__':
    unittest.main()