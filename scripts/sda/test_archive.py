import hashlib
import json
import unittest
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from archive import packages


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

    def test_notice(self):
        from ops import changes, notice
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as temp:
            before = Path(temp)/'before.json'
            series = json.loads(Path('data/sda/manifest.json').read_text())
            latest = series.pop(max(series))
            before.write_text(json.dumps(series))
            items = changes(before)
            for pr in ('https://example.org/pull/1', None):
                message = notice('repo','run',pr,items)
                self.assertIn(latest['sha256'],message)
                self.assertIn(latest['url'],message)
                self.assertIn('SharePoint',message)
                self.assertIn(pr or 'blocked',message)
        self.assertNotIn('SharePoint',notice('repo','run',None,[]))
