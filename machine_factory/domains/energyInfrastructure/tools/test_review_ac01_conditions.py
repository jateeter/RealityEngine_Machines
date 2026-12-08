from copy import deepcopy
import unittest
from review_ac01_conditions import check_packet,validate_submission


class ConditionDecisionTests(unittest.TestCase):
    def setUp(self):
        self.register=check_packet()
        self.submission={'registerSHA256':'fixture-hash','reviewClass':'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','reviewerIdentity':'john.teeter@urban.systems','reviewedAt':'2026-12-07','competenceStatement':'TEST FIXTURE ONLY','independenceOrConflictStatement':'TEST FIXTURE ONLY','explicitReviewerAuthorization':'TEST FIXTURE ONLY','decisions':[{'conditionId':'R05-C03','disposition':'ACCEPT_FOR_DECLARED_SCOPE','rationale':'TEST FIXTURE ONLY','conditionStatus':'ACKNOWLEDGED_ONGOING'}]}

    def test_scope_acknowledgement_does_not_issue_acceptance(self):
        r=validate_submission(self.register,self.submission,'fixture-hash')
        self.assertFalse(r['parentReviewDecisionsChanged']);self.assertFalse(r['signedCertificateIssued']);self.assertFalse(r['completeCaseExecuted'])

    def test_no_execution_closure_by_approval(self):
        self.submission['decisions'][0].update(conditionId='R06-C04',conditionStatus='SATISFIED')
        with self.assertRaises(ValueError):validate_submission(self.register,self.submission,'fixture-hash')

    def test_missing_identity_attestation_or_hash_refused(self):
        for key in ['competenceStatement','independenceOrConflictStatement','explicitReviewerAuthorization','registerSHA256','reviewerIdentity']:
            x=deepcopy(self.submission);x[key]=''
            with self.assertRaises(ValueError):validate_submission(self.register,x,'fixture-hash')

    def test_owner_review_cannot_claim_independence(self):
        self.submission['reviewClass']='INDEPENDENT_REVIEW'
        with self.assertRaises(ValueError):validate_submission(self.register,self.submission,'fixture-hash')

    def test_appointment_is_not_decision(self):
        self.submission['decisions']=[]
        with self.assertRaises(ValueError):validate_submission(self.register,self.submission,'fixture-hash')

    def test_closure_candidate_requires_specific_evidence(self):
        self.submission['decisions'][0].update(conditionId='R03-C05',conditionStatus='SATISFIED')
        with self.assertRaises(ValueError):validate_submission(self.register,self.submission,'fixture-hash')
        self.submission['decisions'][0]['evidenceRef']='acceptance/ac01-condition-test-evidence.json'
        self.assertEqual(validate_submission(self.register,self.submission,'fixture-hash')['decisionCount'],1)

    def test_duplicate_condition_refused(self):
        self.submission['decisions'].append(deepcopy(self.submission['decisions'][0]))
        with self.assertRaises(ValueError):validate_submission(self.register,self.submission,'fixture-hash')


if __name__=='__main__':unittest.main()
