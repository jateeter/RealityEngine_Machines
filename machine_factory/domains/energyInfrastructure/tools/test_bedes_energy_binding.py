import json
from pathlib import Path
import tempfile
import unittest
from build_bedes_energy_binding import ROOT, render, check
class BedesEnergyBindingTests(unittest.TestCase):
    def test_reproduction(self):self.assertEqual(check(ROOT),[])
    def test_source_substitution(self):
        for kind in ['term','option','cohort']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                root=Path(td);(root/'assets').mkdir();a=json.loads((ROOT/'assets/bedes-attribute-map.json').read_text())
                if kind=='term':next(t for t in a['selectedTerms'] if t['name']=='Resource Value')['uuid']='wrong'
                elif kind=='option':next(t for t in a['selectedListOptions'] if t['value']=='Wh')['uuid']='wrong'
                else:a['sources']['bedesVersion']='invented'
                (root/'assets/bedes-attribute-map.json').write_text(json.dumps(a))
                with self.assertRaises(ValueError):render(root)
