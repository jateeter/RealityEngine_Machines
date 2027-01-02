"""Reject promotion or substitution of a prepared execution-review packet."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-prepared-contract.py')))


class PreparedContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.value=json.loads(API['PACKET'].read_text())

    def refuse(self,mutate,rehash=False):
        value=deepcopy(self.value);mutate(value)
        if rehash:value['preparedReviewContract']['contractSHA256']=API['sha'](API['canonical'](value['preparedReviewContract']['contract']))
        with self.assertRaises(ValueError):API['verify'](value,archived=True)

    def test_actual_preparation_integrity_without_runtime(self):
        value=API['verify'](deepcopy(self.value),archived=True)
        self.assertEqual(value['result'],'PASS');self.assertFalse(value['executionAuthorized'])
        self.assertTrue(value['archivedIntegrityOnly']);self.assertFalse(value['currentExecutionAuthority'])

    def test_current_signing_path_still_refuses_changed_package(self):
        with self.assertRaisesRegex(ValueError,'Sealed source package differs'):
            API['verify'](deepcopy(self.value))

    def test_archived_mode_rejects_packet_substitution(self):
        value=deepcopy(self.value);value['preparedLocalDate']='2099-01-01'
        with self.assertRaisesRegex(ValueError,'Archived preparation packet binding differs'):
            API['verify'](value,archived=True)

    def test_archive_source_requires_immutable_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            target=root/API['ARCHIVED_SOURCE'].relative_to(API['ROOT'])
            target.parent.mkdir(parents=True)
            receipt=json.loads(API['ARCHIVED_SOURCE'].read_text());receipt['sourceCommit']='HEAD~1'
            target.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError,'Invalid archived preparation source commit'):
                API['archived_package'](deepcopy(self.value),root)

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
