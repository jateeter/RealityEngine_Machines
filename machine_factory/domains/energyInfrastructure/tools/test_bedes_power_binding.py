import json
from pathlib import Path
import shutil
import tempfile
import unittest
from build_bedes_power_binding import ROOT, check, render

class BedesPowerBindingTests(unittest.TestCase):
    def fixture(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);r=Path(temp.name)
        shutil.copytree(ROOT/'assets',r/'assets');return r
    def mutate(self,r,name,fn):
        p=r/'assets'/name;d=json.loads(p.read_text());fn(d);p.write_text(json.dumps(d))
    def test_generated_contract_is_reproducible(self):
        self.assertEqual(check(ROOT),[]);self.assertEqual(len(render(ROOT)),2)
    def test_audit_term_or_option_substitution_rejected(self):
        for fn in [lambda d:next(t for t in d['selectedTerms'] if t['name']=='Power Metric').update(uuid='00000000-0000-0000-0000-000000000000'),lambda d:next(o for o in d['selectedListOptions'] if o['value']=='W').update(uuid='00000000-0000-0000-0000-000000000000')]:
            r=self.fixture();self.mutate(r,'bedes-attribute-map.json',fn);self.assertTrue(check(r))
    def test_false_scope_or_unit_and_schema_relaxation_rejected(self):
        for name,fn in [('bedes-power-binding.json',lambda d:d.update(unit='V')),
                        ('bedes-power-binding.json',lambda d:d.update(voltageCurrentFrequencySupported=True)),
                        ('bedes-power-observations.schema.json',lambda d:d.update(additionalProperties=True))]:
            r=self.fixture();self.mutate(r,name,fn);self.assertTrue(check(r))
if __name__=='__main__':unittest.main()
