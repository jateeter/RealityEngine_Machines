"""Guard scoped owner key rotation without private keys."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-key-rotation.py')))


class RotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.packet=json.loads(API['PACKET'].read_text())

    def refuse(self,change):
        value=deepcopy(self.packet);change(value)
        with self.assertRaises(ValueError):API['verify'](value)

    def test_actual_public_proof_and_scoped_binding(self):
        result=API['verify'](deepcopy(self.packet))
        self.assertEqual(result['result'],'PASS');self.assertFalse(result['executionAuthorized'])

    def test_no_scope_role_or_authority_promotion(self):
        self.refuse(lambda v:v.update(scope='ALL_DOMAIN_OPERATIONS'))
        self.refuse(lambda v:v.update(reviewClass='INDEPENDENT_ENGINEERING_REVIEW'))
        for flag in ('executionAuthorized','nominalDecisionSigned','caseAccepted','independentCertification','domainAdmission'):
            self.refuse(lambda v:v.update({flag:True}))

    def test_public_key_substitution_refused(self):
        self.refuse(lambda v:v.update(newPublicKeyFileSHA256='0'*64))
        self.refuse(lambda v:v.update(newPublicKeyPath=v['oldPublicKeyPath']))
        self.refuse(lambda v:v.update(oldPublicKeyFileSHA256='0'*64))

    def test_missing_owner_direction_or_retirement_refused(self):
        self.refuse(lambda v:v.update(ownerDirection='implicit'))
        self.refuse(lambda v:v.update(oldKeyDisposition='DELETE_HISTORY'))
        self.refuse(lambda v:v.update(organizationalCertificationPolicy='ROTATE_ALL_AUTHORITY'))

    def test_tampered_challenge_or_signature_refused(self):
        self.refuse(lambda v:v['proofOfPossession'].update(challengeBase64='dGFtcGVyZWQ='))
        self.refuse(lambda v:v['proofOfPossession'].update(signatureBase64='dGFtcGVyZWQ='))


if __name__=='__main__':unittest.main()
