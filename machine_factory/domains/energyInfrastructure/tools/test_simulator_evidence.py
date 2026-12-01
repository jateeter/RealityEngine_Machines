from projection_tls_fixture import fixture as projection_fixture
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import ssl
import tempfile
import unittest
from unittest.mock import patch
import observation_inbox as inbox
from simulator_evidence import command,sign,verify
from test_observation_inbox import readback
OBSERVED='2026-01-01T00:15:00.000Z'
ACQUIRED='2026-01-01T00:15:01.000Z'
EVALUATED='2026-01-01T00:15:01.500Z'
class SimulatorEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.material=tempfile.TemporaryDirectory();root=Path(cls.material.name);cls.key=root/'key';cls.cert=root/'cert'
        command(['genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(cls.key)])
        command(['req','-new','-x509','-key',str(cls.key),'-sha384','-days','1','-subj','/CN=TEST_ONLY_SIMULATOR','-out',str(cls.cert)])
        cls.certificate=cls.cert.read_text();cls.pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cls.certificate)).hexdigest()
    @classmethod
    def tearDownClass(cls):cls.material.cleanup()
    def setUp(self):
        self.enterContext(projection_fixture())
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.directory=Path(self.tmp.name)/'inbox';self.config=inbox.configuration(self.pin,simulator_epoch='synthetic.boot.1');self.store=inbox.ObservationInbox.create(self.directory,self.config)
        self.block=readback()['blockHex']
    def statement(self,sequence=1,observed=OBSERVED,quality='GOOD'):
        return {'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':self.store.config_digest,'serverCertificateSHA256':self.pin,'epoch':'synthetic.boot.1','sequence':sequence,'observedAt':observed,'quality':quality,'clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(bytes.fromhex(self.block)).hexdigest()}
    def poll(self,sequence=1):
        result=readback(sequence);result['transport']['peerCertificateSHA256']=self.pin
        with patch.object(inbox,'read_block',return_value=result),patch.object(inbox,'now',return_value=ACQUIRED):return self.store.poll(9000,None)
    def consume(self,evidence,sequence=1,certificate=None):
        with patch.object(inbox,'now',return_value=EVALUATED):return self.store.consume_simulated(sequence,evidence,certificate or self.certificate)
    def test_real_signature_yields_simulation_scoped_numeric_data(self):
        self.poll();r=self.consume(sign(self.statement(),self.key));self.assertTrue(r['simulatorEvidenceVerified']);self.assertFalse(r['assetTruthQualified']);self.assertFalse(r['nativeSourceWritten']);self.assertEqual(r['controlAction'],'DENY')
        observations=r['observations'];self.assertEqual(observations['sourceQuality'],'GOOD');self.assertTrue(observations['allDataEligible']);self.assertFalse(observations['sourceAuthenticated']);self.assertEqual([o['value'] for o in observations['observations']],['12.5','230','400','60'])
        self.assertEqual(r['timeBasis'],'SIGNED_SIMULATOR_OBSERVATION');self.assertEqual(r['clockConfidence'],'SIMULATED_CLOCK_BOUND')
    def test_bad_and_unknown_signed_quality_stay_held(self):
        for quality in ['BAD','UNKNOWN']:
            with self.subTest(quality=quality):
                s=self.statement(quality=quality);verified=verify(sign(s,self.key),self.certificate,self.config,self.store.config_digest,self.block,ACQUIRED,EVALUATED,0,None);self.assertEqual(verified['quality'],quality)
        self.poll();r=self.consume(sign(self.statement(quality='BAD'),self.key));self.assertFalse(r['observations']['allDataEligible']);self.assertEqual(self.store.inspect()['consumed'],1)
    def test_tamper_and_wrong_signature_never_consume(self):
        self.poll();e=sign(self.statement(),self.key);e['statement']['quality']='BAD'
        with self.assertRaises(ValueError):self.consume(e)
        e=sign(self.statement(),self.key);e['signature']='AAAA'
        with self.assertRaises(ValueError):self.consume(e)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_wrong_certificate_and_missing_signature(self):
        self.poll()
        for evidence,cert in [(sign(self.statement(),self.key),'not a certificate'),({'statement':self.statement()},self.certificate)]:
            with self.assertRaises(ValueError):self.consume(evidence,certificate=cert)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_semantic_mutations_even_signed_fail(self):
        self.poll()
        for key,value in [('configurationSHA256','0'*64),('serverCertificateSHA256','0'*64),('epoch','other.boot'),('sequence',0),('sequence',True),('sequence',2),('clockUncertaintyMs',101),('clockUncertaintyMs',True),('clockAuthority','UTC_CERTIFIED'),('calibrationRevision','unreviewed'),('blockSHA256','0'*64),('quality','TRUSTED'),('observedAt','2026-01-01T00:15:02.000Z'),('observedAt','2025-01-01T00:00:00.000Z')]:
            with self.subTest(key=key,value=value):
                s=self.statement();s[key]=value
                with self.assertRaises(ValueError):self.consume(sign(s,self.key))
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_uncertainty_is_included_in_freshness(self):
        self.poll();e=sign(self.statement(),self.key)
        with patch.object(inbox,'now',return_value='2026-01-01T00:15:02.000Z'),self.assertRaises(ValueError):self.store.consume_simulated(1,e,self.certificate)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_replay_after_reopen_and_sequence_progress(self):
        self.poll();first=sign(self.statement(),self.key);self.consume(first);self.store=inbox.ObservationInbox(self.directory,self.config)
        self.poll(2)
        with self.assertRaises(ValueError):self.consume(first,2)
        second=sign(self.statement(2,'2026-01-01T00:15:00.100Z'),self.key);self.consume(second,2);self.assertEqual(self.store.inspect()['consumed'],2)
    def test_device_time_cannot_regress_even_with_new_sequence(self):
        self.poll();self.consume(sign(self.statement(),self.key));self.poll(2)
        with self.assertRaises(ValueError):self.consume(sign(self.statement(2,OBSERVED),self.key),2)
        self.assertEqual(self.store.inspect()['consumed'],1)
    def test_plain_consume_cannot_bypass_configured_evidence(self):
        self.poll()
        with self.assertRaises(ValueError):self.store.consume(1)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_unsigned_inbox_cannot_enable_evidence_from_payload(self):
        other=inbox.ObservationInbox.create(Path(self.tmp.name)/'unsigned',inbox.configuration(self.pin))
        with self.assertRaises(ValueError):other.consume_simulated(1,sign(self.statement(),self.key),self.certificate)
    def test_decoder_failure_rolls_back_evidence_and_watermark(self):
        self.poll()
        with patch.object(inbox,'project',side_effect=ValueError('decoder')),self.assertRaises(ValueError):self.consume(sign(self.statement(),self.key))
        self.assertEqual(self.store.inspect()['consumed'],0)
        with closing(sqlite3.connect(self.store.path)) as c:self.assertEqual(c.execute('SELECT count(*) FROM simulator_evidence').fetchone()[0],0)
    def test_proof_corruption_detected(self):
        self.poll();self.consume(sign(self.statement(),self.key))
        with closing(sqlite3.connect(self.store.path)) as c,c:c.execute("UPDATE simulator_evidence SET digest='bad'")
        with self.assertRaises(ValueError):self.store.inspect()
