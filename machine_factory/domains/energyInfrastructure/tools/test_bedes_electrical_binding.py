import json
from pathlib import Path
import tempfile
import unittest
from build_bedes_electrical_binding import ROOT, render, check
class BedesElectricalBindingTests(unittest.TestCase):
    def test_reproduction(self):self.assertEqual(check(ROOT),[])
    def test_bedes_substitution(self):
        for kind in ['term','option','cohort']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                root=Path(td);(root/'assets').mkdir();(root/'intake/public-models/sunspec').mkdir(parents=True)
                for p in ['assets/source-receipt.json','intake/public-models/sunspec/model_203.json']:(root/p).write_bytes((ROOT/p).read_bytes())
                a=json.loads((ROOT/'assets/bedes-attribute-map.json').read_text())
                if kind=='term':next(t for t in a['selectedTerms'] if t['name']=='Power Metric')['uuid']='wrong'
                elif kind=='option':next(o for o in a['selectedListOptions'] if o['value']=='Hz')['uuid']='wrong'
                else:a['sources']['bedesVersion']='invented'
                (root/'assets/bedes-attribute-map.json').write_text(json.dumps(a))
                with self.assertRaises(ValueError):render(root)
