import json
from pathlib import Path
import tempfile
import unittest
from build_bedes_carbon_binding import ROOT, render, check
class BedesCarbonBindingTests(unittest.TestCase):
    def test_reproduction(self):self.assertEqual(check(ROOT),[])
    def test_source_substitution(self):
        for kind in ['term','option','unit','cohort']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                root=Path(td);(root/'assets').mkdir();a=json.loads((ROOT/'assets/bedes-attribute-map.json').read_text())
                term=next(t for t in a['selectedTerms'] if t['name']=='Emissions Factor')
                if kind=='term':term['uuid']='wrong'
                elif kind=='unit':term['sourceUnit']='g/unit'
                elif kind=='option':next(o for o in a['selectedListOptions'] if o['value']=='CO2e')['uuid']='wrong'
                else:a['sources']['bedesVersion']='invented'
                (root/'assets/bedes-attribute-map.json').write_text(json.dumps(a))
                with self.assertRaises(ValueError):render(root)
