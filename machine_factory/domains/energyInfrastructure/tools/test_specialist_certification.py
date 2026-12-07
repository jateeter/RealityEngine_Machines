import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from specialist_behaviors import canonical,digest
from specialist_certification import CHECKS,verify_certificate,load_policy

OPENSSL=shutil.which('openssl')
@unittest.skipUnless(OPENSSL,'OpenSSL unavailable; signed certification gate not verified')
class Certification(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.private=self.root/'issuer.key';self.public=self.root/'issuer.pem'
        subprocess.run([OPENSSL,'genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(self.private)],check=True,capture_output=True)
        subprocess.run([OPENSSL,'pkey','-in',str(self.private),'-pubout','-out',str(self.public)],check=True,capture_output=True)
        (self.root/'evidence.json').write_text('{"kind":"SYNTHETIC_UNIT_FIXTURE_NOT_RELEASE_EVIDENCE"}')
        self.body={'certificateId':'fixture-only','issuer':'independent-fixture-reviewer','subject':'fixture-specialist','scheme':'fixture-scheme','assuranceClass':'ORGANIZATIONAL',
          'scopeSHA256':'1'*64,'capabilitySHA256':'2'*64,'representationSHA256':'3'*64,'issuedAtMs':100,'expiresAtMs':1000,
          'assessment':{'reviewerPrincipal':'fixture-reviewer','checks':{k:'PASS' for k in CHECKS}},
          'evidence':[{'path':'evidence.json','sha256':hashlib.sha256((self.root/'evidence.json').read_bytes()).hexdigest()}]}
        self.policy={'issuers':{self.body['issuer']:{'enabled':True,'publicKeyFile':str(self.public),'publicKeyFileSHA256':hashlib.sha256(self.public.read_bytes()).hexdigest(),'schemes':['fixture-scheme']}},'acceptedAssuranceClasses':['ORGANIZATIONAL'],'requireExternalAccreditation':False,'maxStatusAgeMs':500}
        self.expected={k:self.body[k] for k in ('subject','scopeSHA256','capabilitySHA256','representationSHA256')}
    def sign(self,body):
        value=subprocess.run([OPENSSL,'dgst','-sha384','-sign',str(self.private)],input=canonical(body),capture_output=True,check=True)
        return {'payload':deepcopy(body),'signature':base64.b64encode(value.stdout).decode()}
    def verify(self,body=None,state=None):
        body=self.body if body is None else body
        state=state or {'certificateId':body['certificateId'],'certificateSHA256':digest(body),'status':'GOOD','issuedAtMs':100,'expiresAtMs':500}
        return verify_certificate(self.sign(body),self.sign(state),self.policy,self.expected,self.root,now_ms=200,openssl=OPENSSL)
    def test_scoped_fixture_verification_is_not_authority_or_admission(self):
        r=self.verify();self.assertFalse(r['actuationAuthorized']);self.assertFalse(r['domainAdmission'])
    def test_required_capability_and_context(self):
        for edit in ('missing-check','failed-check','changed-scope','self-review','expired','synthetic'):
            b=deepcopy(self.body)
            if edit=='missing-check':b['assessment']['checks'].pop('liveCapability')
            elif edit=='failed-check':b['assessment']['checks']['wireInteroperability']='NOT_RUN'
            elif edit=='changed-scope':b['scopeSHA256']='4'*64
            elif edit=='self-review':b['assessment']['reviewerPrincipal']=b['subject']
            elif edit=='expired':b['expiresAtMs']=200
            else:b['assuranceClass']='SYNTHETIC_TEST'
            with self.assertRaises(ValueError):self.verify(b)
    def test_revoked_and_stale_status(self):
        for status in ('REVOKED','SUSPENDED'):
            with self.assertRaises(ValueError):self.verify(state={'certificateId':self.body['certificateId'],'certificateSHA256':digest(self.body),'status':status,'issuedAtMs':100,'expiresAtMs':500})
        with self.assertRaises(ValueError):self.verify(state={'certificateId':self.body['certificateId'],'certificateSHA256':digest(self.body),'status':'GOOD','issuedAtMs':0,'expiresAtMs':200})
    def test_signature_and_trust_key(self):
        cert=self.sign(self.body);cert['payload']['expiresAtMs']=900
        with self.assertRaises(ValueError):verify_certificate(cert,self.sign({}),self.policy,self.expected,self.root,now_ms=200,openssl=OPENSSL)
        self.policy['issuers'][self.body['issuer']]['publicKeyFileSHA256']='0'*64
        with self.assertRaises(ValueError):self.verify()
    def test_evidence_drift(self):
        (self.root/'evidence.json').write_text('changed')
        with self.assertRaises(ValueError):self.verify()
    def test_registered_certifier_rejects_unrelated_fixture_private_key(self):
        policy=load_policy(Path(__file__).resolve().parents[1]/'acceptance/specialist-certification-policy.json')
        body=deepcopy(self.body);body['issuer']='john.teeter@urban.systems'
        body['scheme']='energy-specialist-organizational-v1';body['assuranceClass']='INDEPENDENT_ORGANIZATIONAL'
        with self.assertRaisesRegex(ValueError,'Unverified issuer signature'):
            verify_certificate(self.sign(body),self.sign({}),policy,self.expected,self.root,now_ms=200,openssl=OPENSSL)

    def test_external_accreditation_not_inferred(self):
        self.policy['requireExternalAccreditation']=True
        with self.assertRaises(ValueError):self.verify()

if __name__=='__main__':unittest.main()
