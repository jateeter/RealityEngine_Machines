from projection_tls_fixture import fixture as projection_fixture
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import observation_inbox as m
ROOT=m.ROOT
READING=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())
PIN='a'*64
T='2026-01-01T00:15:00.000Z'
T1='2026-01-01T00:15:01.000Z'
def readback(transaction=1):return {'blockHex':READING['blockHex'],'transport':{'tlsVersion':'TLSv1.3','cipher':'TLS_AES_256_GCM_SHA384','group':'X25519MLKEM768','peerCertificateSHA256':PIN},'transactionId':transaction,'unitId':1,'startAddress':0,'registerCount':107,'simulationOnly':True,'controlAction':'DENY'}
class ObservationInboxTests(unittest.TestCase):
    def setUp(self):
        self.projection=self.enterContext(projection_fixture())
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.directory=Path(self.tmp.name)/'inbox';self.config=m.configuration(PIN);self.store=m.ObservationInbox.create(self.directory,self.config)
    def poll(self,time=T):
        sequence=self.store.inspect()['acquired']+1
        with patch.object(m,'read_block',return_value=readback(sequence)),patch.object(m,'now',return_value=time):return self.store.poll(9000,None)
    def consume(self,sequence,time=T1):
        with patch.object(m,'now',return_value=time):return self.store.consume(sequence)
    def test_readonly_receipt_and_allowlisted_ref01_profile(self):
        self.poll();before=self.store.inspect()
        receipt=self.store.receipt(1);self.assertEqual(receipt['readback'],readback())
        receipt['readback']['blockHex']='bad'
        self.assertEqual(self.store.receipt(1)['readback'],readback());self.assertEqual(self.store.inspect(),before)
        for sequence in [0,True,'1',2]:
            with self.assertRaises(ValueError):self.store.receipt(sequence)
        cfg=m.configuration(PIN,reading_profile='REF01_STORAGE')
        m.validate_config(cfg)
        self.assertEqual(cfg['readingContext']['sourceIdentity']['identifier'],'REF01.pcc.203')
        self.assertEqual(cfg['readingContext']['sourceProjection'],'assets/function-bindings/ref01_connected.json')
        self.assertIn('assets/function-bindings/ref01_connected.json',cfg['sourcePins'])
        cfg['readingContext']['sourceIdentity']['identifier']='substituted'
        with self.assertRaises(ValueError):m.validate_config(cfg)

    def test_readback_context_and_no_quality_promotion(self):
        self.poll();r=self.consume(1);self.assertTrue(r['collectorAcquisitionBound']);self.assertFalse(r['assetTruthQualified']);self.assertEqual(r['clockConfidence'],'LOCAL_UNQUALIFIED');self.assertEqual(r['timeBasis'],'COLLECTOR_RECEIPT_NOT_DEVICE_OBSERVATION')
        o=r['observations'];self.assertEqual(o['meterAssetId'],'fixture.meter');self.assertEqual(o['functionProjectionId'],'projection.fixture.meter.Meter');self.assertFalse(o['sourceAuthenticated']);self.assertEqual(o['sourceQuality'],'UNKNOWN');self.assertFalse(r['nativeSourceWritten']);self.assertEqual(r['controlAction'],'DENY')
        for p in o['observations']:self.assertIsNone(p['value']);self.assertIn('SOURCE_QUALITY_NOT_GOOD',p['reasons'])
    def test_restart_replay_and_out_of_order(self):
        self.poll();self.poll(T1)
        with self.assertRaises(ValueError):self.consume(2)
        self.assertEqual(self.store.inspect()['consumed'],0);self.consume(1)
        self.store=m.ObservationInbox(self.directory,self.config)
        with self.assertRaises(ValueError):self.consume(1)
        self.consume(2);self.assertEqual(self.store.inspect()['consumed'],2)
    def test_failed_poll_never_advances(self):
        before=self.store.inspect()
        with patch.object(m,'read_block',side_effect=ValueError('TLS failure')),self.assertRaises(ValueError):self.store.poll(9000,None)
        self.assertEqual(self.store.inspect(),before)
    def test_consume_missing_and_invalid_sequence(self):
        for sequence in [0,-1,True,'1',1]:
            with self.subTest(sequence=sequence),self.assertRaises(ValueError):self.consume(sequence)
    def test_source_or_config_drift_cannot_reopen(self):
        for field,value in [('serverCertificateSHA256','b'*64),('maxAgeMs',3000),('readingContext',{}),('controlAction','ALLOW')]:
            config=json.loads(m.encode(self.config));config[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):m.ObservationInbox(self.directory,config)
        with patch.object(m,'configuration',return_value={}):
            with self.assertRaises(ValueError):self.store.inspect()
    def test_clock_regression_does_not_commit(self):
        self.poll();before=self.store.inspect()
        with self.assertRaises(ValueError):self.poll('2026-01-01T00:14:59.000Z')
        with self.assertRaises(ValueError):self.consume(1,'2026-01-01T00:14:59.000Z')
        self.assertEqual(self.store.inspect(),before)
    def test_expired_receipt_holds_even_transport_authenticated(self):
        self.poll();r=self.consume(1,'2026-01-01T00:15:02.001Z')
        for p in r['observations']['observations']:self.assertIn('STALE_READING',p['reasons'])
    def test_response_loss_after_commit_remains_consumed(self):
        self.poll();code="import os,sys;from observation_inbox import ObservationInbox,configuration;s=ObservationInbox(sys.argv[1],configuration('a'*64));s.consume(1);os._exit(77)"
        child=subprocess.run([sys.executable,'-c',code,str(self.directory)],cwd=ROOT/'tools',capture_output=True,text=True,timeout=30);self.assertEqual(child.returncode,77)
        self.store=m.ObservationInbox(self.directory,self.config)
        with self.assertRaises(ValueError):self.consume(1)
    def test_death_before_commit_rolls_back(self):
        self.poll();code="import sqlite3,os,sys;c=sqlite3.connect(sys.argv[1],isolation_level=None);c.execute('BEGIN IMMEDIATE');c.execute('UPDATE metadata SET consumed=1');os._exit(78)"
        child=subprocess.run([sys.executable,'-c',code,str(self.store.path)],capture_output=True,text=True,timeout=30);self.assertEqual(child.returncode,78);self.assertEqual(self.store.inspect()['consumed'],0);self.consume(1)
    def test_concurrent_writer_fails_without_retry(self):
        c=sqlite3.connect(self.store.path,isolation_level=None)
        try:
            c.execute('BEGIN IMMEDIATE')
            with patch.object(m,'read_block') as reader,self.assertRaises(sqlite3.OperationalError):self.store.poll(9000,None)
            reader.assert_not_called()
        finally:c.close()
    def test_consistency_corruption_and_peer_forgery_fail(self):
        self.poll()
        with closing(sqlite3.connect(self.store.path)) as c, c:c.execute("UPDATE receipts SET digest='bad'")
        with self.assertRaises(ValueError):self.store.inspect()
        with closing(sqlite3.connect(self.store.path)) as c, c:
            value=json.loads(c.execute('SELECT body FROM receipts').fetchone()[0]);value['readback']['transport']['peerCertificateSHA256']='b'*64;c.execute('UPDATE receipts SET body=?,digest=?',(m.encode(value),m.digest(value)))
        with self.assertRaises(ValueError):self.store.inspect()
    def test_bad_poll_object_never_commits(self):
        result=readback();result['simulationOnly']=False
        with patch.object(m,'read_block',return_value=result),patch.object(m,'now',return_value=T),self.assertRaises(ValueError):self.store.poll(9000,None)
        self.assertEqual(self.store.inspect()['acquired'],0)
    def test_decoder_failure_does_not_consume(self):
        self.poll()
        with patch.object(m,'project',side_effect=ValueError('decoder')),self.assertRaises(ValueError):self.consume(1)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_existing_missing_private_symlink_and_hardlink_stores(self):
        with self.assertRaises(FileExistsError):m.ObservationInbox.create(self.directory,self.config)
        missing=Path(self.tmp.name)/'missing';missing.mkdir(mode=0o700)
        with self.assertRaises(ValueError):m.ObservationInbox(missing,self.config)
        self.directory.chmod(0o755)
        with self.assertRaises(ValueError):self.store.inspect()
        self.directory.chmod(0o700)
        link=Path(self.tmp.name)/'link';link.symlink_to(self.directory,target_is_directory=True)
        with self.assertRaises(ValueError):m.ObservationInbox(link,self.config)
        import os
        os.link(self.store.path,Path(self.tmp.name)/'hardlink')
        with self.assertRaises(ValueError):self.store.inspect()
    def test_capacity_bound_prevents_network(self):
        with patch.object(m.ObservationInbox,'LIMIT',1):
            self.poll()
            with patch.object(m,'read_block') as reader,self.assertRaises(ValueError):self.store.poll(9000,None)
            reader.assert_not_called()

    def test_invalid_native_scale_cannot_consume(self):
        result=readback();block=bytearray.fromhex(result['blockHex']);block[12:14]=(11).to_bytes(2,'big');result['blockHex']=block.hex()
        with patch.object(m,'read_block',return_value=result),patch.object(m,'now',return_value=T):self.store.poll(9000,None)
        with self.assertRaises(ValueError):self.consume(1)
        self.assertEqual(self.store.inspect()['consumed'],0)
    def test_inbox_identity_is_distinct_and_stable(self):
        other=m.ObservationInbox.create(Path(self.tmp.name)/'other',self.config)
        self.assertNotEqual(self.store.inspect()['inboxId'],other.inspect()['inboxId'])
        self.assertEqual(self.store.inspect()['inboxId'],m.ObservationInbox(self.directory,self.config).inspect()['inboxId'])

    def test_projection_worker_loss_does_not_consume_or_fallback(self):
        self.poll()
        self.projection['process'].terminate();self.projection['process'].wait(timeout=5)
        with self.assertRaises((OSError,ValueError)):self.consume(1)
        self.assertEqual(self.store.inspect()['consumed'],0)
