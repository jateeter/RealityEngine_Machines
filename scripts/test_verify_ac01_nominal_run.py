"""Refuse false promotion or broken joins in actual signed nominal-run evidence."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-nominal-run.py')))


class NominalEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.value=json.loads(API['EVIDENCE'].read_text())

    def refuse(self,mutate):
        value=deepcopy(self.value);mutate(value)
        with self.assertRaises(ValueError):API['verify'](value)

    def test_actual_signed_reviewed_run_is_execution_not_acceptance(self):
        result=API['verify'](deepcopy(self.value))
        self.assertTrue(result['completeCaseExecuted']);self.assertFalse(result['caseAccepted'])
        self.assertFalse(result['currentExecutionAuthority']);self.assertFalse(result['domainAdmission'])

    def test_no_case_certification_current_authority_or_physical_promotion(self):
        for flag in ('caseAccepted','independentCertification','domainAdmission','physicalEquipmentQualified','currentExecutionAuthorityGrantedByThisPacket'):
            self.refuse(lambda v:v.update({flag:True}))
        self.refuse(lambda v:v['result'].update(caseAccepted=True))

    def test_fixture_partial_and_missing_criterion_refused(self):
        self.refuse(lambda v:v['result'].update(qualificationFixture=True))
        self.refuse(lambda v:v['result'].update(validationOnly=True))
        self.refuse(lambda v:v['result']['validation']['criteria'].pop())
        self.refuse(lambda v:v['result']['validation']['criteria'][2].update(status='FIXTURE_REVIEW_ONLY_NOT_APPROVED'))

    def test_owner_signature_and_class_cannot_be_substituted(self):
        self.refuse(lambda v:v['executionReviewEnvelope'].update(signature='AAAA'))
        self.refuse(lambda v:v['executionReviewEnvelope']['payload'].update(reviewClass='INDEPENDENT_ENGINEERING_REVIEW'))
        self.refuse(lambda v:v.update(reviewPublicKeySHA256='0'*64))

    def test_missing_voter_and_false_readback_refused(self):
        self.refuse(lambda v:v['owners'][0]['audit'][0]['memberResults'].pop('rust'))
        self.refuse(lambda v:v['owners'][0].update(readbackSHA256='0'*64))
        self.refuse(lambda v:v['owners'][0].update(sourceRemoved=False))

    def test_utility_signature_not_just_hash_checked(self):
        def mutate(v):
            owner=v['owners'][0];owner['utilityEnvelope']['signature']='AAAA'
            owner['utilityRequest']['requestSHA256']=API['sha'](API['canonical'](owner['utilityEnvelope']))
        self.refuse(mutate)

    def test_expired_review_changed_bundle_and_false_continuity_refused(self):
        self.refuse(lambda v:v['result'].update(completedAtMs=v['executionReviewEnvelope']['payload']['expiresAtMs']))
        self.refuse(lambda v:v.update(nativeBundleCanonicalSHA256='0'*64))
        self.refuse(lambda v:v['finalTrip'].update(criticalServedW=2000))

    def test_private_content_and_policy_commitment_substitution_refused(self):
        self.refuse(lambda v:v.update(privateDirectory='/Users/example/private'))
        self.refuse(lambda v:v.update(originalExecutionPolicySHA256='0'*64))
        self.refuse(lambda v:v.update(verification='CURRENT_EXECUTION_AUTHORIZED'))


if __name__=='__main__':unittest.main()
