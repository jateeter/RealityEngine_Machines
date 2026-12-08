from copy import deepcopy
from fractions import Fraction as F
import hashlib,json,shutil,tempfile,unittest
from pathlib import Path
from review_ac01_r01 import ROOT,assess

class R01(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name)
        request=json.loads((ROOT/'acceptance/ac01-engineering-review.json').read_text())
        for rel in [p['path'] for p in request['sourcePins']]+['acceptance/ac01-engineering-review.json']:
            dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest)
        return root
    def fraction(self,d):return F(d['numerator'])/F(d['denominator'])
    def change(self,root,rel,edit,rebind=False):
        p=root/rel;d=json.loads(p.read_text());edit(d);p.write_text(json.dumps(d))
        if rebind:
            p=root/'acceptance/ac01-engineering-review.json';r=json.loads(p.read_text())
            next(x for x in r['sourcePins'] if x['path']==rel)['sha256']=hashlib.sha256((root/rel).read_bytes()).hexdigest();p.write_text(json.dumps(r))
    def test_nominal_exact_energy_and_headroom(self):
        d=assess();self.assertTrue(d['allNominalArithmeticChecksPass'])
        self.assertEqual(self.fraction(d['closingStoredKWh']),F('3.16425'))
        self.assertEqual(self.fraction(d['maximumStoredKWh']),F('4.72675'))
        self.assertEqual(self.fraction(d['importHeadroomKw']),0)
        self.assertEqual(self.fraction(d['reserveHeadroomKWh']),F('0.16425'))
    def test_illustrative_variations_are_not_approved_or_native(self):
        d=assess();s=d['illustrativeSensitivityNotNativeExecution']
        self.assertFalse(s['plus100WNetDemandAtInitialCharging']['withinDeclaredImportLimit'])
        self.assertFalse(s['dischargeEfficiency0_72WithSameSchedule']['reserveMaintained'])
        self.assertIsNone(d['reviewer']);self.assertFalse(d['completeCaseExecuted']);self.assertEqual(d['controlAction'],'DENY')
    def test_source_drift_refuses_before_assessment(self):
        root=self.fixture();self.change(root,'assets/ac01-ramp-profile.json',lambda d:d.update(responseDelayMs=0))
        with self.assertRaisesRegex(ValueError,'Review source changed'):assess(root)
    def test_rebound_inconsistent_time_basis_refuses(self):
        root=self.fixture();self.change(root,'assets/ac01-ramp-profile.json',lambda d:d.update(intervalDurationMs=899000),True)
        with self.assertRaisesRegex(ValueError,'interval basis'):assess(root)
    def test_out_of_envelope_is_reported_not_approved(self):
        root=self.fixture();self.change(root,'assets/ac01-dispatch-scenario.json',lambda d:d['schedule'][3].update(storagePowerKw='5'),True)
        d=assess(root);self.assertFalse(d['allNominalArithmeticChecksPass']);self.assertFalse(d['domainAdmission'])

if __name__=='__main__':unittest.main()
