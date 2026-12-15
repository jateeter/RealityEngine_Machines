"""Real signature checks with synthetic connector assertions, never live cleanup."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import base64,hashlib,json,shutil,subprocess,tempfile,unittest
from cleanup_source_inventory import build_inventory,validate_inventory,challenge,assess_receipts,MEMBERS
from specialist_behaviors import canonical,digest
from durable_storage import ROOT


class CleanupInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.openssl=shutil.which('openssl')
        if not cls.openssl:raise RuntimeError('OpenSSL required; signature tests cannot be skipped')
        cls.private=cls.root/'test.key';cls.public=cls.root/'test.pem'
        subprocess.run([cls.openssl,'genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(cls.private)],check=True,capture_output=True)
        subprocess.run([cls.openssl,'pkey','-in',str(cls.private),'-pubout','-out',str(cls.public)],check=True,capture_output=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.bindings={m:{'runtimeInstanceSHA256':digest({'syntheticInstance':m}),'connectorId':'test.reader','endpointIdentity':'urn:ei:synthetic:cleanup-reader'} for m in MEMBERS}
        self.inventory=build_inventory('a'*64,self.bindings);self.request=challenge(self.inventory,100)
        self.policy={'kind':'TEST_ONLY_SCOPED_CLEANUP_CONNECTOR_TRUST_POLICY','maxReceiptAgeMs':30000,'connectors':{'test.reader':{'enabled':True,'endpointIdentity':'urn:ei:synthetic:cleanup-reader','members':list(MEMBERS),'publicKeyFile':str(self.public),'publicKeyFileSHA256':hashlib.sha256(self.public.read_bytes()).hexdigest()}}}
    def body(self,index=0):
        row=self.inventory['resources'][index]
        return {'kind':'TEST_ONLY_SCOPED_SOURCE_ABSENCE_RECEIPT','connectorId':row['connectorId'],'endpointIdentity':row['endpointIdentity'],'inventorySHA256':digest(self.inventory),'challengeSHA256':digest(self.request),'scope':self.inventory['scope'],'member':row['member'],'sourceId':row['sourceId'],'runtimeInstanceSHA256':row['runtimeInstanceSHA256'],'observedAtMs':120,'expiresAtMs':400,'sourceAbsent':True,'ownedSubscriptionClosed':True,'readbackEvidenceSHA256':'c'*64,'actuationAuthorized':False}
    def sign(self,body):
        sig=subprocess.run([self.openssl,'dgst','-sha384','-sign',str(self.private)],input=canonical(body),check=True,capture_output=True).stdout
        return {'payload':deepcopy(body),'signature':base64.b64encode(sig).decode()}
    def assess(self,receipts,**kw):return assess_receipts(self.inventory,self.request,receipts,self.policy,now_ms=kw.get('now_ms',150),openssl=self.openssl)
    def test_five_known_native_instances_have_distinct_namespaces(self):
        self.assertEqual(len(self.inventory['resources']),5);self.assertEqual(sum(r['sourceId']=='energy.source' for r in self.inventory['resources']),4);validate_inventory(self.inventory)
    def test_missing_runtime_binding_refuses(self):
        self.bindings.pop('go')
        with self.assertRaises(ValueError):build_inventory('a'*64,self.bindings)
    def test_shrunk_or_reordered_inventory_refuses(self):
        for rows in [self.inventory['resources'][:-1],list(reversed(self.inventory['resources']))]:
            with self.assertRaises(ValueError):validate_inventory({**self.inventory,'resources':rows})
    def test_duplicate_runtime_instance_refuses(self):
        self.bindings['go']['runtimeInstanceSHA256']=self.bindings['cpp']['runtimeInstanceSHA256']
        with self.assertRaises(ValueError):build_inventory('a'*64,self.bindings)
    def test_empty_shipped_policy_stays_blocked(self):
        p=json.loads((ROOT/'acceptance/r06-cleanup-connector-policy.json').read_text());self.policy=p;r=self.assess([])
        self.assertEqual(r['missingRequiredMembers'],list(MEMBERS));self.assertTrue(r['serviceScopeStillBlocked'])
        with self.assertRaises(ValueError):self.assess([self.sign(self.body())])
    def test_five_valid_signatures_do_not_qualify_external_cleanup(self):
        r=self.assess([self.sign(self.body(i)) for i in range(5)]);self.assertTrue(r['requiredNativeAssertionsPresent']);self.assertEqual(r['missingRequiredMembers'],[])
        self.assertEqual(r['connectorLiveQualification'],'NOT_ESTABLISHED_BY_SIGNATURE')
        for key in ['inventoryComplete','allSourcesRemoved','dispositionAuthorized','sourceRemovedByAssessor','sharedProviderShutdownAuthorized','permissionRestored','domainAdmission']:self.assertIs(r[key],False)
    def test_original_scope_source_runtime_and_endpoint_substitution_refuse(self):
        for field in ['scope','sourceId','runtimeInstanceSHA256','endpointIdentity','inventorySHA256','challengeSHA256']:
            body=self.body();body[field]='d'*64
            with self.subTest(field=field),self.assertRaises(ValueError):self.assess([self.sign(body)])
    def test_tampered_signature_refuses(self):
        receipt=self.sign(self.body());receipt['payload']['expiresAtMs']=500
        with self.assertRaises(ValueError):self.assess([receipt])
    def test_expired_future_and_overlong_receipts_refuse(self):
        for changes in [{'expiresAtMs':150},{'observedAtMs':151},{'observedAtMs':99},{'expiresAtMs':40000}]:
            body={**self.body(),**changes}
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.assess([self.sign(body)])
    def test_old_or_other_challenge_refuses(self):
        old=self.sign(self.body());self.request=challenge(self.inventory,100)
        with self.assertRaises(ValueError):self.assess([old])
        with self.assertRaises(ValueError):self.assess([],now_ms=40000)
    def test_duplicate_member_cannot_fill_a_missing_member(self):
        receipt=self.sign(self.body())
        with self.assertRaises(ValueError):self.assess([receipt,receipt])
    def test_changed_trusted_key_pin_refuses(self):
        self.policy['connectors']['test.reader']['publicKeyFileSHA256']='f'*64
        with self.assertRaises(ValueError):self.assess([self.sign(self.body())])
    def test_absence_subscription_and_permission_claims_refuse(self):
        for change in [{'sourceAbsent':False},{'ownedSubscriptionClosed':False},{'actuationAuthorized':True}]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.assess([self.sign({**self.body(),**change})])
    def test_model_supplied_key_or_extra_proof_members_refuse(self):
        with self.assertRaises(ValueError):self.assess([self.sign({**self.body(),'publicKeyFile':str(self.public)})])
    def test_unknown_or_unapproved_connector_members_refuse(self):
        self.policy['connectors']['test.reader']['members']=['cpp']
        with self.assertRaises(ValueError):self.assess([self.sign(self.body(1))])
    def test_mutable_caller_receipt_is_frozen_before_signature_io(self):
        import cleanup_source_inventory as module
        receipt=self.sign(self.body());real=module.verify_envelope
        def verify(envelope,*args):
            receipt['payload']['sourceId']='changed-after-input-freeze'
            return real(envelope,*args)
        with patch.object(module,'verify_envelope',side_effect=verify):r=self.assess([receipt])
        self.assertEqual(len(r['verifiedReceipts']),1);self.assertFalse(r['dispositionAuthorized'])
    def test_inventory_completeness_or_shared_shutdown_promotion_refuses(self):
        for change in [{'inventoryComplete':True},{'sharedProviderShutdownAuthorized':True},{'externalDiscovery':'COMPLETE'}]:
            with self.subTest(change=change),self.assertRaises(ValueError):validate_inventory({**self.inventory,**change})


if __name__=='__main__':unittest.main()
