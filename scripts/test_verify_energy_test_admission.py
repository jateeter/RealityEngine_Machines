"""Keep TEST_ONLY admission traces separate from native and production proof."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest
API=runpy.run_path(str(Path(__file__).with_name('verify-energy-test-admission.py')))


class TestOnlyAdmissionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.value=json.loads(API['EVIDENCE'].read_text())

    def refuse(self,mutate):
        v=deepcopy(self.value);mutate(v)
        with self.assertRaises(ValueError):API['verify'](v)

    def test_actual_test_only_success_failure_and_production_refusals(self):
        result=API['verify'](deepcopy(self.value))
        self.assertTrue(result['workflowRehearsalComplete']);self.assertFalse(result['productionApproval'])
        self.assertFalse(result['independentCertification']);self.assertFalse(result['domainAdmission'])

    def test_no_production_or_independent_review_promotion(self):
        for flag in ('productionApproval','independentReviewPerformed','productionDomainAdmitted','productionTagOrReleasePublished','domainAdmission'):
            self.refuse(lambda v:v.update({flag:True}))
        self.refuse(lambda v:v.update(approvalContext='PRODUCTION'))
        self.refuse(lambda v:v['summary'].update(actualNativeParity='PASS'))
        self.refuse(lambda v:v['fixtureApproval']['machinesPR']['approvalReviews'][0].update(state='APPROVED',independentReviewPerformed=True))

    def test_source_candidate_and_waiver_bindings_cannot_change(self):
        self.refuse(lambda v:v.update(sourceOperatorWaiverSHA256='0'*64))
        self.refuse(lambda v:v.update(operatorWaiverSHA256='0'*64))
        self.refuse(lambda v:v['sourceCandidateFiles'].update({'machine_factory/domains/energyInfrastructure/machines/ENX001.json':'0'*64}))
        self.refuse(lambda v:v['summary'].update(candidateSourceBasis='ALL_ENERGY_CLONES_QUALIFIED'))

    def test_failed_gate_cannot_be_cleared_or_finalized(self):
        self.refuse(lambda v:v['negative'].update(state='APPROVED_MERGED'))
        self.refuse(lambda v:v['negative'].update(approvalReceiptExists=True))
        self.refuse(lambda v:v['negative']['events'][-1].update(exitCode=0))
        self.refuse(lambda v:v['negative'].update(forgeReleaseRecords=1))

    def test_missing_events_receipts_or_voters_refused(self):
        self.refuse(lambda v:v['positiveEvents'].pop())
        self.refuse(lambda v:v['fixtureScopeReceipts'].pop())
        self.refuse(lambda v:v['fixtureScopeReceipts'][0]['engines'].pop())
        self.refuse(lambda v:v['productionGateRefusals'].pop())

    def test_real_tag_release_or_forged_raw_log_digest_refused(self):
        self.refuse(lambda v:v['fixtureApproval'].update(tag='domain/energy-infrastructure/v1.0.0'))
        self.refuse(lambda v:v['fixtureReleases'][0].update(forgeOperation='REAL_RELEASE'))
        self.refuse(lambda v:v['positiveEvents'][0].update(logSHA256='0'*64))

    def test_local_paths_and_source_admission_claim_refused(self):
        self.refuse(lambda v:v.update(localPath='/Users/example/fixture'))
        self.refuse(lambda v:v['summary'].update(sourceManifestStatus='accepted'))
        self.refuse(lambda v:v['summary'].update(productionCandidateUnchanged=False))


if __name__=='__main__':unittest.main()
