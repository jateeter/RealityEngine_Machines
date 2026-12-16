"""Operator signing guards using ephemeral TEST_ONLY keys; never John Teeter's key."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

API=runpy.run_path(str(Path(__file__).with_name('ac01-owner-execution-review.py')))


class OwnerSigningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='TEST_ONLY_ac01_signer_')
        cls.directory=Path(cls.temp.name);cls.openssl=shutil.which('openssl')
        if not cls.openssl:raise RuntimeError('OpenSSL required for real signature tests')
        cls.private=cls.directory/'TEST_ONLY.key';cls.public=cls.directory/'TEST_ONLY.pem'
        subprocess.run([cls.openssl,'genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:P-384','-out',str(cls.private)],check=True,capture_output=True)
        cls.private.chmod(0o600)
        subprocess.run([cls.openssl,'pkey','-in',str(cls.private),'-pubout','-out',str(cls.public)],check=True,capture_output=True)
        p=API['PACKETS'];cls.prepared=json.loads((p/'ac01-current-execution-review-contract.json').read_text())['preparedReviewContract']
        cls.draft=json.loads((p/'ac01-execution-decision.UNSIGNED.json').read_text())
        cls.policy=json.loads((p/'ac01-execution-policy.DISABLED.json').read_text())
        original=cls.draft['payload']['reviewerPrincipal'];test='TEST_ONLY_WORKFLOW_SIGNER'
        cls.draft['payload']['reviewerPrincipal']=test
        cls.policy['reviewers']={test:cls.policy['reviewers'][original]}
        cls.policy['reviewers'][test].update(publicKeyFile=str(cls.public),publicKeyFileSHA256=API['sha'](cls.public.read_bytes()))

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def sign(self,draft=None,policy=None,competence='TEST_ONLY cryptographic fixture; no engineering competence asserted.'):
        return API['signed_review'](self.prepared,draft or self.draft,policy or self.policy,
            private_key=self.private,competence=competence,openssl=self.openssl,now_ms=1000)

    def test_actual_signature_joins_and_preserves_nominal_limits(self):
        draft=deepcopy(self.draft);policy=deepcopy(self.policy)
        envelope,enrolled=self.sign()
        review=API['verify_execution_review'](self.prepared['contract'],self.prepared['overlay'],envelope,enrolled,
            openssl=self.openssl,now_ms=1001,rehearsal=False)
        self.assertEqual(review['reviewerPrincipal'],'TEST_ONLY_WORKFLOW_SIGNER')
        self.assertFalse(review['domainAdmission']);self.assertFalse(review['independentCertification'])
        self.assertEqual(envelope['payload']['rationale'],draft['payload']['rationale'])
        self.assertEqual(self.draft,draft);self.assertEqual(self.policy,policy)

    def test_home_relative_private_key_path_is_expanded(self):
        home_relative=Path('~')/os.path.relpath(self.private,Path.home())
        envelope,policy=API['signed_review'](self.prepared,self.draft,self.policy,
            private_key=home_relative,competence='TEST_ONLY home-path expansion fixture.',
            openssl=self.openssl,now_ms=1000)
        result=API['verify_execution_review'](self.prepared['contract'],self.prepared['overlay'],
            envelope,policy,openssl=self.openssl,now_ms=1001)
        self.assertEqual(result['reviewerPrincipal'],'TEST_ONLY_WORKFLOW_SIGNER')

    def test_missing_private_key_has_actionable_error(self):
        with self.assertRaisesRegex(ValueError,'Signing key file not found'):
            API['signed_review'](self.prepared,self.draft,self.policy,
                private_key=self.directory/'MISSING_TEST_ONLY.key',competence='TEST_ONLY',
                openssl=self.openssl,now_ms=1000)

    def test_signing_prompts_visible_and_payload_file_private(self):
        original=subprocess.run
        seen=[]
        def observe(command,**kwargs):
            if '-sign' in command:
                payload=Path(command[-1]);seen.append(True)
                self.assertEqual(payload.stat().st_mode & 0o777,0o600)
                self.assertNotIn('stderr',kwargs)
                self.assertNotIn('capture_output',kwargs)
                self.assertNotIn('input',kwargs)
                self.assertEqual(json.loads(payload.read_text())['scope'],'PINNED_NOMINAL_FIVE_STEP_SIMULATION')
            return original(command,**kwargs)
        with patch.object(subprocess,'run',side_effect=observe):self.sign()
        self.assertEqual(seen,[True])

    def test_missing_competence_refused(self):
        for text in ('',' ', 'x'*4001):
            with self.assertRaises(ValueError):self.sign(competence=text)

    def test_changed_contract_and_scope_refused(self):
        for field in ('contractSHA256','overlaySHA256','conditionsSHA256'):
            draft=deepcopy(self.draft);draft['payload'][field]='0'*64
            with self.assertRaises(ValueError):self.sign(draft=draft)
        draft=deepcopy(self.draft);draft['payload']['scope']='ALL_DOMAIN_OPERATIONS'
        with self.assertRaises(ValueError):self.sign(draft=draft)

    def test_existing_authority_or_fixture_cannot_be_promoted(self):
        for field,value in [('decision','AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION'),
                            ('qualificationFixture',True),('reviewClass','INDEPENDENT_ENGINEERING_REVIEW')]:
            draft=deepcopy(self.draft);draft['payload'][field]=value
            with self.assertRaises(ValueError):self.sign(draft=draft)
        policy=deepcopy(self.policy);policy['reviewers']['TEST_ONLY_WORKFLOW_SIGNER']['enabled']=True
        with self.assertRaises(ValueError):self.sign(policy=policy)

    def test_public_key_hash_and_signature_mismatch_refused(self):
        policy=deepcopy(self.policy);policy['reviewers']['TEST_ONLY_WORKFLOW_SIGNER']['publicKeyFileSHA256']='0'*64
        with self.assertRaises(ValueError):self.sign(policy=policy)
        envelope,enrolled=self.sign();envelope['payload']['rationale']='tampered'
        with self.assertRaises(ValueError):API['verify_execution_review'](self.prepared['contract'],self.prepared['overlay'],envelope,enrolled,openssl=self.openssl,now_ms=1001)

    def test_expired_approval_and_excess_lifetime_refused(self):
        envelope,policy=self.sign()
        with self.assertRaises(ValueError):API['verify_execution_review'](self.prepared['contract'],self.prepared['overlay'],envelope,policy,openssl=self.openssl,now_ms=envelope['payload']['expiresAtMs'])
        with self.assertRaises(ValueError):API['signed_review'](self.prepared,self.draft,self.policy,private_key=self.private,competence='TEST_ONLY',openssl=self.openssl,lifetime_ms=3600001)

    def test_preparation_command_cannot_include_execution_flags(self):
        command=['python3',str(API['DOMAIN']/'tools/run_ac01_complete.py'),'--prepare-review-contract','unused','--review-decision','unused']
        with self.assertRaisesRegex(ValueError,'Preparation-only'):API['current_inputs'](command,self.prepared)
        with self.assertRaisesRegex(ValueError,'Original separate runner'):API['current_inputs'](['python3','other-script','unused'],self.prepared)


if __name__=='__main__':unittest.main()
