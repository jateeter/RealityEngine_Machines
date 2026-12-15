"""Current requests preserve decisions and refuse stale or promoted evidence."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from build_ac01_parent_packets import ROOT, PREFIX, REHEARSAL, INDEX, APPLICABILITY, build, check


class ParentPacketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.repo=Path(cls.temp.name)/'repo'
        cls.root=cls.repo/PREFIX
        shutil.copytree(ROOT,cls.root,ignore=shutil.ignore_patterns('node_modules','__pycache__'))
        for name in [REHEARSAL,'docs/handoffs/energy-infrastructure/r01-c02-boundary-evidence.json','docs/handoffs/energy-infrastructure/r06-nominal-reconciliation-evidence.json']:
            dst=cls.repo/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT.parents[2]/name,dst)
        cls.publish()

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    @classmethod
    def publish(cls):
        for name,raw in build(cls.root).items():
            path=cls.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(raw)

    @contextmanager
    def changed(self,name,edit,repo=False):
        path=(self.repo if repo else self.root)/name;old=path.read_bytes()
        value=json.loads(old);edit(value);path.write_text(json.dumps(value))
        try:yield
        finally:path.write_bytes(old)

    def test_seven_pending_parents_and_all_conditions_carried(self):
        files=build(self.root);index=json.loads(files[INDEX])
        self.assertEqual([r['id'] for r in index['parentReviews']],['R%02d'%n for n in range(2,9)])
        self.assertEqual(index['conditionCount'],34);self.assertFalse(index['decisionRecorded'])
        packets=[json.loads(files[r['packet']]) for r in index['parentReviews']]
        rows={r['id']:r for p in packets for r in p['conditions']}
        self.assertEqual(rows['R06-C04']['status'],'SATISFIED_EXACT_PINNED_NOMINAL_SCOPE')
        self.assertEqual(rows['R07-C01']['status'],'ACKNOWLEDGED_ONGOING')
        self.assertEqual(rows['R08-C05']['status'],'OPEN')
        self.assertTrue(all(p['disposition']=='PENDING' and p['reviewer'] is None and not p['responseReceived'] for p in packets))

    def test_no_duplicate_child_request_or_independence_claim(self):
        files=build(self.root)
        for name,raw in files.items():
            if name.endswith('.json'):
                value=json.loads(raw)
                for flag in ['decisionRecorded','executionAuthorized','completeCaseExecuted','independentReviewCompleted','signedCertificateIssued','domainAdmission']:
                    self.assertIs(value[flag],False)

    def test_current_applicability_preserves_domain_targets(self):
        app=json.loads(build(self.root)[APPLICABILITY]);rows={r['id']:r for r in app['rows']}
        self.assertEqual(len(rows),11);self.assertEqual(app['qualifiedOasisOperations'],[])
        self.assertIn('REQUIRED',rows['PROJECT_UTILITY']['selection'])
        self.assertEqual(rows['BACNET_MQTT']['selection'],'SEPARATE_DOMAIN_PROVIDER_TARGET')
        self.assertTrue(app['historicalAdvisoryEvidence']['liveResultRecorded'])
        self.assertFalse(app['historicalAdvisoryEvidence']['currentEndpointHealthChecked'])
        self.assertFalse(app['nativeSoapWsdlToolchainRequired'])

    def test_read_only_deterministic(self):
        protected=['acceptance/ac01-engineering-review.json','acceptance/ac01-condition-decisions.json','acceptance/cases.json','acceptance/ac01-complete-review-policy.json']
        before=[(self.root/p).read_bytes() for p in protected]
        self.assertEqual(build(self.root),build(self.root));self.assertEqual(check(self.root)['parentPackets'],7)
        self.assertEqual(before,[(self.root/p).read_bytes() for p in protected])

    def test_missing_packet_refuses(self):
        with self.changed(INDEX,lambda v:v['parentReviews'].pop()):
            with self.assertRaises(ValueError):check(self.root)

    def test_stale_runtime_or_historical_advisory_pin_refuses(self):
        for name in ['tools/ac01_complete_execution.py','agent-candidates/energy-advisory/live-qualification.json','assets/fsgim-integration-context.json']:
            path=self.root/name;old=path.read_bytes();path.write_bytes(old+b'\n')
            try:
                with self.assertRaises(ValueError):check(self.root)
            finally:path.write_bytes(old)

    def test_promoted_fixture_or_criterion_refuses_preparation(self):
        for mutate in [lambda v:v['result'].update(completeCaseExecuted=True),
                       lambda v:v['result']['validation']['criteria'][2].update(status='OBSERVED_PASS_REVIEWED_SIMULATION'),
                       lambda v:v['result']['validation']['criteria'].pop()]:
            with self.changed(REHEARSAL,mutate,repo=True):
                with self.assertRaises(ValueError):build(self.root)

    def test_model_advisory_cannot_supply_actuation_authority(self):
        with self.changed('agent-candidates/energy-advisory/live-qualification.json',lambda v:v.update(actuationAuthorized=True)):
            with self.assertRaises(ValueError):build(self.root)

    def test_parent_response_cannot_be_hidden_in_request(self):
        with self.changed('acceptance/ac01-current-parent-reviews/r02.json',lambda v:v.update(disposition='ACCEPTED')):
            with self.assertRaises(ValueError):check(self.root)


if __name__=='__main__':unittest.main()
