"""Reject promotion or substitution of a prepared execution-review packet."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-prepared-contract.py')))


class PreparedContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.value=json.loads(API['PACKET'].read_text())

    def refuse(self,mutate,rehash=False):
        value=deepcopy(self.value);mutate(value)
        if rehash:value['preparedReviewContract']['contractSHA256']=API['sha'](API['canonical'](value['preparedReviewContract']['contract']))
        with self.assertRaises(ValueError):API['verify'](value)

    def test_actual_preparation_integrity_without_runtime(self):
        value=API['verify'](deepcopy(self.value))
        self.assertEqual(value['result'],'PASS');self.assertFalse(value['executionAuthorized'])

    def test_no_authority_or_runtime_promotion(self):
        for flag in ['executionAuthorized','workDirectoryCreated','caseAccepted','domainAdmission','signingAuthorityEnrolled']:
            self.refuse(lambda v:v.update({flag:True}))
        self.refuse(lambda v:v.update(nativeWorkersStarted=5))
        self.refuse(lambda v:v['preparedReviewContract'].update(executionAuthorized=True))

    def test_no_source_criteria_or_scope_substitution_even_with_new_digest(self):
        self.refuse(lambda v:v['preparedReviewContract']['contract'].update(packageSHA256='0'*64),True)
        self.refuse(lambda v:v['preparedReviewContract']['contract']['criteria'].pop(),True)
        self.refuse(lambda v:v['preparedReviewContract']['contract'].update(scope='ALL_DOMAIN_OPERATIONS'),True)

    def test_no_owner_or_required_gate_promotion(self):
        self.refuse(lambda v:v['ownerWorkflowReviewStatus'].update(executionAuthorized=True))
        self.refuse(lambda v:v.update(requiredNextGate='AUTOMATIC_EXECUTION'))
        self.refuse(lambda v:v.update(defaultReviewPolicySHA256='0'*64))
        self.refuse(lambda v:v.update(verificationScope='RUNTIME_APPROVED'))

    def test_private_paths_and_material_refused(self):
        self.refuse(lambda v:v.update(localPath='/Users/example/private-runtime'))
        self.refuse(lambda v:v.update(key='-----BEGIN PRIVATE KEY-----'))


if __name__=='__main__':unittest.main()
