from projection_tls_fixture import fixture as projection_fixture
import hashlib
import ssl
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import observation_inbox as inbox
import authenticated_observation_ingress as ingress
from simulator_evidence import command, sign
from writer_authority import WriterAuthority
from test_observation_inbox import readback

OBSERVED='2026-01-01T00:15:00.000Z'
ACQUIRED='2026-01-01T00:15:01.000Z'
EVALUATED='2026-01-01T00:15:01.500Z'

class FakeNativeCore:
    """Unit boundary spy only; real native execution is the separate live probe."""
    def __init__(self,grant):
        self.epoch,self.revision,self.lease_ms=grant.epoch,grant.revision(),grant.lease_ms
        self.calls=[];self.revocations=0
    def bind_owner(self,fn):self.owner=fn
    def revoke(self):self.revocations+=1
    def deliver(self,vector,*clock):
        if not self.owner():raise ValueError('Owner invalid')
        self.calls.append(list(vector))
        return {'ingested':True,'simulationInvoked':vector[14]==1,'reason':'TEST_ONLY_SPY','controlAction':'DENY'}

class AuthenticatedIngressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.material=tempfile.TemporaryDirectory();root=Path(cls.material.name);cls.key=root/'key';cls.cert=root/'cert'
        command(['genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(cls.key)])
        command(['req','-new','-x509','-key',str(cls.key),'-sha384','-days','1','-subj','/CN=TEST_ONLY_INGRESS','-out',str(cls.cert)])
        cls.certificate=cls.cert.read_text();cls.pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cls.certificate)).hexdigest()
    @classmethod
    def tearDownClass(cls):cls.material.cleanup()
    def setUp(self):
        self.enterContext(projection_fixture())
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.config=inbox.configuration(self.pin,simulator_epoch='ingress.boot.1')
        self.store=inbox.ObservationInbox.create(Path(self.tmp.name)/'inbox',self.config)
        received=readback();received['transport']['peerCertificateSHA256']=self.pin
        with patch.object(inbox,'read_block',return_value=received),patch.object(inbox,'now',return_value=ACQUIRED):self.store.poll(1,None)
        self.authority=WriterAuthority.create_test_only(Path(self.tmp.name)/'writers')
        self.authority.enroll_test_only(ingress.WriterGrant.scope_for(self.store))
        self.grant=ingress.WriterGrant.issue_test_only(self.store,self.authority)
        self.core=FakeNativeCore(self.grant)
        self.bridge=ingress.AuthenticatedObservationIngress(self.store,self.grant,self.core)
    def evidence(self,**changes):
        s={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':self.store.config_digest,'serverCertificateSHA256':self.pin,'epoch':'ingress.boot.1','sequence':1,'observedAt':OBSERVED,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(bytes.fromhex(readback()['blockHex'])).hexdigest()}
        return sign({**s,**changes},self.key)
    def deliver(self,evidence=None,bridge=None):
        with patch.object(inbox,'now',return_value=EVALUATED),patch.object(ingress,'now',return_value=EVALUATED):
            return (bridge or self.bridge).deliver(1,evidence or self.evidence(),self.certificate)
    def test_valid_signed_stored_receipt_is_only_frame_source(self):
        e=self.evidence();before=inbox.encode(e);r=self.deliver(e)
        self.assertEqual(inbox.encode(e),before);self.assertEqual(len(self.core.calls),1)
        self.assertEqual(len(self.core.calls[0]),32);self.assertTrue(r['signatureVerified'])
        self.assertEqual(r['controlAction'],'DENY');self.assertFalse(r['physicalTruthVerified'])
    def test_tampered_signature_revokes_before_native_write(self):
        e=self.evidence();e['statement']['quality']='BAD'
        with self.assertRaises(ValueError):self.deliver(e)
        self.assertEqual(self.core.calls,[]);self.assertEqual(self.core.revocations,1)
    def test_signed_wrong_epoch_or_configuration_refused(self):
        for i,fields in enumerate([{'epoch':'other'},{'configurationSHA256':'0'*64}]):
            authority=WriterAuthority.create_test_only(Path(self.tmp.name)/('new-authority-'+str(i)))
            authority.enroll_test_only(ingress.WriterGrant.scope_for(self.store))
            grant=ingress.WriterGrant.issue_test_only(self.store,authority);core=FakeNativeCore(grant)
            bridge=ingress.AuthenticatedObservationIngress(self.store,grant,core)
            with self.subTest(fields=fields),self.assertRaises(ValueError):self.deliver(self.evidence(**fields),bridge)
            self.assertEqual(core.calls,[])
    def test_replay_and_reopen_refuse_native_delivery(self):
        e=self.evidence();self.deliver(e)
        with self.assertRaises(ValueError):self.deliver(e)
        reopened=inbox.ObservationInbox(self.store.path.parent,self.config)
        with self.assertRaises(ValueError):ingress.WriterGrant.issue_test_only(reopened,self.authority)
        self.assertEqual(reopened.inspect()['consumed'],1)
    def test_grant_expiry_and_source_drift_deny(self):
        with patch.object(ingress.time,'monotonic',return_value=self.grant.expires_monotonic),self.assertRaises(ValueError):self.deliver()
        self.assertEqual(self.core.calls,[])
        authority=WriterAuthority.create_test_only(Path(self.tmp.name)/'drift-authority')
        authority.enroll_test_only(ingress.WriterGrant.scope_for(self.store))
        grant=ingress.WriterGrant.issue_test_only(self.store,authority);core=FakeNativeCore(grant)
        fresh=ingress.AuthenticatedObservationIngress(self.store,grant,core)
        with patch.object(ingress,'source_pins',return_value=()),self.assertRaises(ValueError):self.deliver(bridge=fresh)
        self.assertEqual(core.calls,[])
    def test_wrong_native_scope_refused_at_construction(self):
        core=FakeNativeCore(self.grant);core.revision='0'*64
        with self.assertRaises(ValueError):ingress.AuthenticatedObservationIngress(self.store,self.grant,core)
    def test_native_failure_consumes_once_and_revokes(self):
        with patch.object(self.core,'deliver',side_effect=ValueError('native failure')),self.assertRaises(ValueError):self.deliver()
        self.assertEqual(self.store.inspect()['consumed'],1);self.assertEqual(self.core.revocations,1)
    def test_valid_bad_quality_delivers_hold_not_fake_eligibility(self):
        r=self.deliver(self.evidence(quality='BAD'))
        self.assertFalse(r['nativeResult']['simulationInvoked']);self.assertEqual(self.core.revocations,0)
    def test_no_caller_claimed_frame_or_authentication_flags(self):
        e=self.evidence();e['verified']=True;e['vector']=[0]*32
        with self.assertRaises(ValueError):self.deliver(e)
        self.assertEqual(self.core.calls,[])
    def test_grant_limits_and_unsigned_inbox(self):
        for kwargs in [{'lease_ms':True},{'lease_ms':0},{'lease_ms':1001},{'lifetime_ms':60001}]:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):ingress.WriterGrant.issue_test_only(self.store,self.authority,**kwargs)
        unsigned=inbox.ObservationInbox.create(Path(self.tmp.name)/'unsigned',inbox.configuration(self.pin))
        with self.assertRaises(ValueError):ingress.WriterGrant.issue_test_only(unsigned,self.authority)

    def test_revoked_grant_cannot_be_rebound(self):
        e=self.evidence();e['signature']='AAAA'
        with self.assertRaises(ValueError):self.deliver(e)
        with self.assertRaises(ValueError):ingress.AuthenticatedObservationIngress(self.store,self.grant,FakeNativeCore(self.grant))

    def test_explicit_revocation_invalidates_owner_callback(self):
        self.assertTrue(self.core.owner())
        self.bridge.revoke()
        self.assertFalse(self.core.owner())
        self.assertTrue(self.grant._state.revoked)
        self.assertEqual(self.core.revocations,1)
    def test_revocation_storage_failure_still_revokes_local_core(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.authority.path,isolation_level=None)) as c:
            c.execute('BEGIN EXCLUSIVE')
            with self.assertRaises(sqlite3.Error):self.bridge.revoke()
            self.assertEqual(self.core.revocations,1)
            self.assertFalse(self.core.owner())
            c.rollback()
        # The failed commit is not reported as durable revocation; owner retries explicitly.
        self.bridge.revoke()
        self.assertFalse(self.authority.is_active(self.grant.enrollment_id,self.grant.scope()))

    def test_grant_expiring_during_authority_lookup_is_denied(self):
        end=self.grant.expires_monotonic
        with patch.object(ingress.time,'monotonic',side_effect=[end-1,end]):
            self.assertFalse(self.core.owner())

    def test_success_acknowledges_only_the_consumed_receipt(self):
        self.deliver()
        self.assertEqual(self.store.native_deliveries(),[{'sequence':1,'revision':self.grant.revision(),'status':'ACKNOWLEDGED'}])

    def test_unresolved_intent_fences_restart_and_durable_enrollment(self):
        self.store.begin_native_delivery(1,self.grant.revision())
        restarted_grant=ingress.WriterGrant.issue_test_only(self.store,self.authority)
        restarted_core=FakeNativeCore(restarted_grant)
        with self.assertRaisesRegex(ValueError,'Unresolved native delivery'):
            ingress.AuthenticatedObservationIngress(self.store,restarted_grant,restarted_core)
        self.assertFalse(self.authority.is_active(self.grant.enrollment_id,self.grant.scope()))
        self.assertEqual(self.store.inspect()['consumed'],0)
        self.assertEqual(restarted_core.calls,[])

    def test_acknowledgement_failure_keeps_uncertainty_and_revokes(self):
        with patch.object(self.store,'acknowledge_native_delivery',side_effect=ValueError('ack failure')):
            with self.assertRaises(ValueError):self.deliver()
        self.assertEqual(len(self.core.calls),1)
        self.assertEqual(self.store.inspect()['consumed'],1)
        self.assertEqual(self.store.native_deliveries()[0]['status'],'PENDING')
        self.assertFalse(self.authority.is_active(self.grant.enrollment_id,self.grant.scope()))

    def test_owner_callback_denies_source_drift_at_use(self):
        with patch.object(ingress,'source_pins',return_value=()):
            self.assertFalse(self.core.owner())
        self.assertEqual(self.core.calls,[])
