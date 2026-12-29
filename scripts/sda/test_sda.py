import copy
import json
import unittest
from main import ROOT, MANIFEST, Index, number, validate, extract, RAW
from publish import reviewed, summary


class TestSda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.series = [json.loads(p.read_text()) for p in sorted((ROOT/'history').glob('*.json'))]

    def test_known(self):
        march, june, september = map(summary,self.series[:3])
        self.assertEqual([x['states']['AU']['d'] for x in [march,june,september]], [13779,14235,14537])
        self.assertEqual(march['states']['NSW']['p'],5137)
        self.assertEqual(june['states']['AU']['f'],683826723)
        self.assertIsNone(march['states']['ACT']['r'])
        self.assertIsNone(september['states']['AU']['r'])
        self.assertIsNone(number('<11'))
        self.assertEqual(number(0),0)
        self.assertRaises(ValueError,number,'unknown')

    def test_hold(self):
        self.assertEqual(len(reviewed(self.series,{})),1)
        alerts = self.series[2]['alerts']
        self.assertTrue(any('213 -> 103' in a for a in alerts))
        self.assertTrue(any('P.3' in a for a in alerts))

    def test_totals(self):
        x=copy.deepcopy(self.series[0])
        x['tables']['5']['AU'][-1]+=1
        self.assertRaises(ValueError,validate,x,None)

    def test_source(self):
        for key,meta in json.loads(MANIFEST.read_text()).items():
            if not (RAW/(meta['sha256']+'.xlsx')).exists():
                self.skipTest('Run update.py online to cache originals')
            self.assertEqual(extract(key,meta)['tables'],next(x for x in self.series if x['date']==key)['tables'])

    def test_index(self):
        parser=Index()
        link='<a href="/media/4570/download?attachment">Supplement P SDA 2025-26 Q4</a>'
        parser.feed(link)
        self.assertIn('2026-06-30',parser.links)
        self.assertRaises(ValueError,parser.feed,link)

    def test_rounding(self):
        x=copy.deepcopy(self.series[1])
        x['alerts']=[]
        validate(x,self.series[0])
        self.assertEqual(x['fundingResidualAUD'],1)
        self.assertFalse(any('P.2 state sum' in a for a in x['alerts']))
        x['tables']['2']['AU'][1]-=1
        self.assertRaises(ValueError, validate, x, self.series[0])

    def test_campaigns(self):
        from pathlib import Path
        from PIL import Image
        for item in json.loads(Path('src/data/sda-history.json').read_text())[1:]:
            folder=ROOT/'linkedin'/item['date']
            for slug in ('01-stock','02-design'):
                with Image.open(folder/(slug+'.png')) as image:
                    self.assertEqual(image.size,(1080,1350))
                    image.verify()
                post=(folder/(slug+'.txt')).read_text()
                self.assertIn(item['url'],post)
                self.assertIn(format(item['states']['AU']['d'],','),post)
                self.assertIn(item['label'],(folder/(slug+'-alt.txt')).read_text())
