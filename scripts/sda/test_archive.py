import hashlib
import json
import unittest
from io import BytesIO
from unittest.mock import Mock, patch
from zipfile import ZipFile

from archive import Library, packages


class ArchiveTests(unittest.TestCase):
    def test_original_packaging(self):
        data = b'workbook bytes'
        meta = json.dumps({'sha256':hashlib.sha256(data).hexdigest()}).encode()
        rows = [('2025-26','Q4','example.xlsx',data), ('2025-26','Q4','example.json',meta)]
        with patch('archive.records', return_value=rows):
            first = list(packages())
            self.assertEqual(first, list(packages()))
        with ZipFile(BytesIO(first[0][2][0][1])) as z:
            self.assertEqual(z.read('example.xlsx'),data)
            self.assertEqual(z.read('example.json'),meta)

    def setUp(self):
        self.lib = Library.__new__(Library)
        self.lib.graph = Mock()
        self.lib.find = Mock(return_value=None)
        self.existing = {'file':{}, '@microsoft.graph.downloadUrl':'https://example.org/original'}

    def test_dry_run_does_not_write(self):
        with self.assertRaises(ValueError):
            self.lib.save('folder','test.zip',b'bytes',True)
        self.lib.graph.assert_not_called()

    def test_never_overwrite(self):
        self.lib.find.return_value = self.existing
        with patch('urllib.request.urlopen', return_value=BytesIO(b'changed')):
            with self.assertRaises(ValueError):
                self.lib.save('folder','test.zip',b'original',False)
        self.lib.graph.assert_not_called()

    def test_upload_then_verify(self):
        self.lib.find.side_effect = [None, self.existing]
        with patch('urllib.request.urlopen', return_value=BytesIO(b'original')):
            self.lib.save('folder','test.zip',b'original',False)
        self.assertIn('conflictBehavior=fail',self.lib.graph.call_args.args[0])
