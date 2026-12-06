import json
from pathlib import Path
import shutil
import tempfile
import unittest
from verify_oasis_review import ROOT, check


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        baseline = json.loads((ROOT/'acceptance/oasis-review-baseline.json').read_text())
        names = [p['path'] for p in baseline['inputs']]
        names += ['acceptance/' + n for n in ['oasis-wire-inventory.json','oasis-engineering-review.json','oasis-review-baseline.json','oasis-review-findings.json']]
        for name in set(names):
            dest = self.root/name; dest.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT/name, dest)

    def change(self, name, action):
        p = self.root/'acceptance'/name; d=json.loads(p.read_text()); action(d); p.write_text(json.dumps(d))

    def test_initial_inventory_integrity(self):
        self.assertEqual(check(self.root), [])

    def test_missing_operation_refused(self):
        self.change('oasis-wire-inventory.json', lambda d:d['operations'].pop())
        self.assertIn('WSDL operation inventory differs from authoritative audit', check(self.root))

    def test_manual_conformance_promotion_refused(self):
        self.change('oasis-engineering-review.json', lambda d:d.update(fullConformance=True))
        self.assertIn('Initial review cannot grant conformance/admission', check(self.root))

    def test_source_drift_refused(self):
        p=self.root/'tools/utility_tls_peer.py'; p.write_text(p.read_text()+'\n')
        self.assertIn('Review input pin drift: tools/utility_tls_peer.py', check(self.root))

    def test_fabricated_wire_evidence_refused(self):
        self.change('oasis-wire-inventory.json', lambda d:d['operations'][0]['wireEvidence'].append('asserted'))
        self.assertIn('Static operation inventory cannot grant qualification', check(self.root))


if __name__ == '__main__':
    unittest.main()
