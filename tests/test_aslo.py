import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from xml.etree.ElementTree import ParseError

from jarabe.model.update.aslo import AsloUpdater, _UpdateChecker


class TestAsloUpdater(unittest.TestCase):
    def setUp(self):
        self.checker = Mock()
        self.checker._bundle.get_activity_version.return_value = '1'
        self.complete = _UpdateChecker._UpdateChecker__downloader_complete_cb

    def _complete_with_xml(self, entry):
        xml = ('<RDF xmlns="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
               'xmlns:em="http://www.mozilla.org/2004/em-rdf#">'
               '<Description>%s</Description></RDF>' % entry)
        result = SimpleNamespace(get_data=lambda: xml.encode('utf-8'))
        self.complete(self.checker, None, result)

    def test_empty_response_completes_the_check(self):
        self.complete(self.checker, None, None)
        self.checker.emit.assert_called_once_with('check-complete', None)

    def test_broken_xml_reports_a_parse_error(self):
        result = SimpleNamespace(get_data=lambda: b'<incomplete')
        self.complete(self.checker, None, result)
        self.checker.emit.assert_called_once()
        signal, error = self.checker.emit.call_args.args
        self.assertEqual('check-complete', signal)
        self.assertIsInstance(error, ParseError)

    def test_entry_without_download_link_completes_the_check(self):
        self._complete_with_xml('<em:version>2</em:version>')
        self.checker.emit.assert_called_once_with('check-complete', None)

    def test_missing_size_does_not_prevent_an_update(self):
        url = 'https://example.test/activity.xo'
        self._complete_with_xml('<em:version>2</em:version>'
                                '<em:updateLink>%s</em:updateLink>' % url)
        self.checker.emit.assert_called_once()
        signal, update = self.checker.emit.call_args.args
        self.assertEqual('check-complete', signal)
        self.assertEqual(url, update.link)
        self.assertEqual(0, update.size)

    def test_no_bundles_completes_without_reporting_progress(self):
        updater = AsloUpdater()
        complete = Mock()
        progress = Mock()
        updater.fetch_update_info([], False, progress, complete, Mock())
        complete.assert_called_once_with([])
        progress.assert_not_called()
