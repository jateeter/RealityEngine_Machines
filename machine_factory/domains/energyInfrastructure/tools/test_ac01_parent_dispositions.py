"""Owner workflow proof is distinct from credentials, execution and admission."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from review_ac01_parent_dispositions import ROOT, STATUS, RECEIPTS, read, validate, build, check
from build_ac01_parent_packets import PREFIX, REHEARSAL


class ParentDispositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.repo=Path(cls.temp.name)/'repo';cls.root=cls.repo/PREFIX
        shutil.copytree(ROOT,cls.root,ignore=shutil.ignore_patterns('node_modules','__pycache__'))
        for name in [REHEARSAL,'docs/handoffs/energy-infrastructure/r01-c02-boundary-evidence.json','docs/handoffs/energy-infrastructure/r06-nominal-reconciliation-evidence.json']:
            dst=cls.repo/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT.parents[2]/name,dst)
        cls.receipt=read(cls.root,RECEIPTS[0])[0]

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def refuse(self,edit):
        value=deepcopy(self.receipt);edit(value)
        with self.assertRaises(ValueError):validate(value,self.root)

    def test_exact_owner_response_and_purpose_preserved(self):
        self.assertEqual(validate(self.receipt,self.root)['reviewId'],'R02')
        self.assertEqual(self.receipt['explicitRationaleResponse'],'approved for purposes of proof of entire workflow of domain acceptance')
        self.assertFalse(self.receipt['engineeringCompetenceEstablished'])
        self.assertIsNone(self.receipt['relevantExperienceProvided'])

    def test_current_view_distinguishes_workflow_from_historical_reviews(self):
        value=build(self.root)
        self.assertEqual(value['ownerWorkflowDecisionsRecorded'],1)
        self.assertEqual(value['pendingWorkflowProofReviews'],['R%02d'%i for i in range(3,9)])
        self.assertEqual(len(value['historicalEngineeringReviewsPending']),7)
        self.assertFalse(value['executionAuthorized']);self.assertFalse(value['domainAdmission'])

    def test_no_runtime_certification_or_baseline_promotion(self):
        for flag in ['executionAuthorized','completeCaseExecuted','caseBaselineUpdated','caseAccepted',
                     'independentReviewCompleted','signingAuthorityEnrolled','signedCertificateIssued','domainAdmission']:
            with self.subTest(flag=flag):self.refuse(lambda v:v.update({flag:True}))

    def test_no_invented_competence_or_changed_rationale(self):
        self.refuse(lambda v:v.update(engineeringCompetenceEstablished=True))
        self.refuse(lambda v:v.update(relevantExperienceProvided='Invented professional credentials'))
        self.refuse(lambda v:v.update(explicitRationaleResponse='Approve physical performance'))

    def test_exact_request_identity_scope_and_model_required(self):
        self.refuse(lambda v:v.update(requestPacketSHA256='0'*64))
        self.refuse(lambda v:v.update(reviewerIdentity='unappointed@example.org'))
        self.refuse(lambda v:v.update(acceptedScope='ALL_DOMAIN_CAPABILITIES'))
        self.refuse(lambda v:v['responseProfile'].update(settlingDeadlineMs=100))

    def test_c04_remains_open_and_existing_conditions_unchanged(self):
        self.refuse(lambda v:v['continuingConditionDispositions'][-1].update(status='SATISFIED'))
        self.refuse(lambda v:v.update(conditionClosureIssued=True))
        self.refuse(lambda v:v['continuingConditionDispositions'].pop())

    def test_status_promotion_refuses(self):
        path=self.root/STATUS;old=path.read_bytes();value=json.loads(old);value['executionAuthorized']=True;path.write_text(json.dumps(value))
        try:
            with self.assertRaises(ValueError):check(self.root)
        finally:path.write_bytes(old)

    def test_read_only_and_deterministic(self):
        names=['acceptance/ac01-engineering-review.json','acceptance/ac01-condition-decisions.json',
               'acceptance/cases.json','acceptance/ac01-complete-review-policy.json',*RECEIPTS]
        before=[(self.root/n).read_bytes() for n in names]
        self.assertEqual(build(self.root),build(self.root));self.assertEqual(check(self.root)['ownerWorkflowDecisionsRecorded'],1)
        self.assertEqual(before,[(self.root/n).read_bytes() for n in names])


if __name__=='__main__':unittest.main()
