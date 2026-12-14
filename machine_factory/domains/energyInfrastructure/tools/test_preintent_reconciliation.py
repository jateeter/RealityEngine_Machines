"""Real signed utility intake and SQLite snapshots; Source events are synthetic."""
from pathlib import Path
import copy,json,sqlite3,tempfile,unittest
from unittest.mock import patch
from ac01_utility_source import UtilityRequestSource,statement
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from operating_service import create,contract
from preintent_reconciliation import assess_preintent
from process_reconciliation import journal_sha
from simulator_evidence import sign
from test_signed_protection_source import SensorKeyFixture


class PreintentTests(SensorKeyFixture,unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.scope='a'*64
        self.owner=self.root/'owner';self.owner.mkdir(mode=0o700)
        self.plant=DurableStorageStore.create(self.root/'plant','preintent.synthetic');self.binding=plant_binding(self.plant)
        self.utility=UtilityRequestSource.create(self.root/'utility',self.pin,self.binding);self.service=self.root/'service';create(self.service,self.binding)
        self.source={'sourceId':contract()[0]['nativeSourcePrefix']+self.scope[:12],'registered':True,'source':{'active':False}}
        events=[{'event':'NATIVE_SOURCE_PROVISIONED','readback':self.source}]
        with sqlite3.connect(self.service/'simulation.sqlite3') as db:db.execute('INSERT INTO service VALUES(?,?,?,?)',(self.scope,contract()[1],'PROVISIONED',json.dumps(events)))
        self.state=self.plant.state_token()['expectedStateSHA256'];self.journal=journal_sha(self.plant.export())
        self.body=statement(self.binding,self.state,self.journal,0,10000);self.envelope=sign(self.body,self.key)

    def assess(self):return assess_preintent(self.service,self.owner,self.root/'plant',self.root/'utility',self.scope,self.plant.run_id,self.pin,self.certificate,self.envelope)
    def consume(self):return self.utility.consume(self.envelope,self.certificate,self.state,self.journal,0,10000)
    def dbbytes(self):return {str(p):p.read_bytes() for p in self.root.rglob('*.sqlite3')}
    def check(self,next_step):
        before=self.dbbytes();r=self.assess();self.assertEqual(self.dbbytes(),before);self.assertFalse((self.owner/'intent').exists())
        self.assertEqual(r['utilityNextStep'],next_step);self.assertEqual(r['intentStorageStatus'],'ABSENT_AT_BOTH_OBSERVATIONS_NOT_HISTORICAL_PROOF')
        self.assertEqual(r['currentUtilityFreshness'],'NOT_ASSESSED');self.assertEqual(r['controlAction'],'DENY');self.assertTrue(r['serviceScopeStillBlocked'])
        for key in ['utilityConsumedByAssessor','commandRetried','ackWritten','serviceRetired','permissionRestored','operationalAuthorizationIssued','domainAdmission']:self.assertIs(r[key],False)
        return r
    def test_unconsumed_signature_rechecked_without_consuming(self):self.assertEqual(self.check(0)['classification'],'PREINTENT_UTILITY_UNCONSUMED_REQUIRES_REVIEW')
    def test_consumed_signature_receipt_join_never_reconsumes(self):
        self.consume();r=self.check(1);self.assertEqual(r['classification'],'PREINTENT_UTILITY_CONSUMED_REQUIRES_REVIEW')
        with self.assertRaises(ValueError):self.consume()
    def test_existing_empty_intent_is_not_absence(self):
        CommandIntentStore.create(self.owner/'intent',self.scope)
        with self.assertRaisesRegex(ValueError,'absent'):self.assess()
    def test_broken_symlink_or_partial_directory_is_not_absence(self):
        (self.owner/'intent').symlink_to(self.root/'missing')
        with self.assertRaisesRegex(ValueError,'absent'):self.assess()
    def test_signed_foreign_bindings_refuse(self):
        for field in ['plantBindingSHA256','stateSHA256','journalSHA256','scenarioSHA256','candidateSHA256']:
            with self.subTest(field=field):
                self.envelope=sign({**self.body,field:'b'*64},self.key)
                with self.assertRaises(ValueError):self.assess()
    def test_tampered_signature_refuses(self):
        self.envelope=copy.deepcopy(self.envelope);self.envelope['statement']['issuedAtMs']=9999
        with self.assertRaises(ValueError):self.assess()
    def test_foreign_signer_pin_refuses(self):
        with self.assertRaises(ValueError):assess_preintent(self.service,self.owner,self.root/'plant',self.root/'utility',self.scope,self.plant.run_id,'b'*64,self.certificate,self.envelope)
    def test_receipt_substitution_refuses(self):
        self.consume();receipt=self.utility.inspect()['lastReceipt'];receipt['requestSHA256']='b'*64
        with sqlite3.connect(self.utility.path) as db:db.execute('UPDATE utility SET last_receipt=?',(json.dumps(receipt),))
        with self.assertRaisesRegex(ValueError,'receipt'):self.assess()
    def test_replay_cursor_inconsistent_with_receipt_refuses(self):
        self.consume()
        with sqlite3.connect(self.utility.path) as db:db.execute('UPDATE utility SET next_step=0')
        with self.assertRaisesRegex(ValueError,'inconsistent'):self.assess()
    def test_eventful_plant_refuses_even_without_intent(self):
        self.plant.advance_evaluation_clock(1)
        with self.assertRaisesRegex(ValueError,'event-free'):self.assess()
    def test_intent_creation_during_signature_check_refuses(self):
        import preintent_reconciliation as module
        real=module._signed_request
        def verify(*a):
            value=real(*a);(self.owner/'intent').mkdir(mode=0o700);return value
        with patch.object(module,'_signed_request',side_effect=verify),self.assertRaisesRegex(ValueError,'absent'):self.assess()
    def test_missing_utility_store_never_reseeds(self):
        missing=self.root/'missing';missing.mkdir(mode=0o700)
        with self.assertRaises(ValueError):assess_preintent(self.service,self.owner,self.root/'plant',missing,self.scope,self.plant.run_id,self.pin,self.certificate,self.envelope)
        self.assertFalse((missing/'simulation.sqlite3').exists())
    def test_consumed_record_outside_original_age_window_refuses(self):
        self.consume()
        with sqlite3.connect(self.utility.path) as db:db.execute('UPDATE utility SET last_evaluated=999999')
        with self.assertRaisesRegex(ValueError,'clock'):self.assess()
    def test_foreign_historical_source_refuses(self):
        source={**self.source,'sourceId':'other-source'}
        with sqlite3.connect(self.service/'simulation.sqlite3') as db:db.execute('UPDATE service SET events=?',(json.dumps([{'event':'NATIVE_SOURCE_PROVISIONED','readback':source}]),))
        with self.assertRaisesRegex(ValueError,'Source'):self.assess()
    def test_read_lock_prevents_utility_writer_commit(self):
        import preintent_reconciliation as module
        real=module._signed_request;blocked=[]
        def verify(*a):
            with sqlite3.connect(self.utility.path,timeout=0) as db:
                db.execute('UPDATE utility SET next_step=1')
                with self.assertRaises(sqlite3.OperationalError):db.commit()
                db.rollback();blocked.append(True)
            return real(*a)
        with patch.object(module,'_signed_request',side_effect=verify):self.check(0)
        self.assertEqual(blocked,[True])


if __name__=='__main__':unittest.main()
