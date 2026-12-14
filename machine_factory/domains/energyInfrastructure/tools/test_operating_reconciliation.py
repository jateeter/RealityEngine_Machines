"""Actual SQLite/simulator assessment tests; service events are synthetic fixtures."""
from pathlib import Path
import json,sqlite3,tempfile,unittest
from unittest.mock import patch
from command_intent_store import CommandIntentStore,digest
from durable_storage import DurableStorageStore
from fenced_storage_adapter import FencedStorageAdapter
from operating_service import create,contract
from operating_reconciliation import assess


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.scope='a'*64;self.plant=DurableStorageStore.create(self.root/'plant','reconciliation.synthetic')
        self.intent=CommandIntentStore.create(self.root/'intent',self.scope);self.adapter=FencedStorageAdapter(self.plant)
        self.service=self.root/'service';create(self.service,self.adapter.identity())
        self.command={'id':'test','storagePowerKw':'2','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}
        self.record={'plantBindingSHA256':self.adapter.identity(),'command':self.command}
        self.source={'sourceId':contract()[0]['nativeSourcePrefix']+self.scope[:12],'registered':True,'source':{'active':False}}
        self.events=[{'event':'NATIVE_SOURCE_PROVISIONED','readback':self.source},
          {'event':'GOVERNED_ACTION_PENDING','actionId':contract()[0]['actionId'],'source':{**self.source,'source':{'active':True}},'command':self.command,'plantBindingSHA256':self.adapter.identity()}]
        self.save_service('ACTION_PENDING')

    def save_service(self,stage):
        with sqlite3.connect(self.service/'simulation.sqlite3') as db:
            db.execute('INSERT OR REPLACE INTO service VALUES(?,?,?,?)',(self.scope,contract()[1],stage,json.dumps(self.events)));db.commit()

    def run_assessment(self):return assess(self.service,self.root/'intent',self.root/'plant',self.scope,self.plant.run_id)

    def bytes(self):return {str(p):p.read_bytes() for p in self.root.rglob('*.sqlite3')}

    def reserve(self):self.intent.reserve(self.record)

    def complete(self,ack=False,service_ack=False):
        self.reserve();response=self.adapter.execute(self.command,lambda:True)
        if ack:self.intent.acknowledge(self.record,response)
        if service_ack:
            self.events.append({'event':'ACTUAL_ACTION_ACKNOWLEDGED','intent':self.intent.inspect(),'journalHeadSHA256':self.plant.export()['headSHA256'],'observation':self.plant.observe()});self.save_service('ACKNOWLEDGED')

    def check(self,classification):
        before=self.bytes();report=self.run_assessment();self.assertEqual(self.bytes(),before)
        self.assertEqual(report['classification'],classification);self.assertTrue(report['serviceScopeStillBlocked'])
        for k in ['commandRetried','ackWritten','serviceRetired','permissionRestored','operationalAuthorizationIssued','domainAdmission']:self.assertIs(report[k],False)
        return report

    def test_empty_intent_remains_unresolved(self):self.check('EMPTY_INTENT_UNRESOLVED')
    def test_pending_without_completion_does_not_mean_not_executed(self):self.reserve();self.check('PENDING_NO_MATCHING_COMPLETION')
    def test_committed_without_ack_never_acknowledges_or_retries(self):self.complete();self.check('PENDING_MATCHING_COMPLETION_NO_ACK');self.assertEqual(self.intent.inspect()['state'],'PENDING')
    def test_intent_ack_does_not_acknowledge_service(self):self.complete(ack=True);self.check('ACK_MATCHING_COMPLETION_SERVICE_PENDING')
    def test_service_ack_never_retires_or_claims_source_removal(self):
        self.complete(ack=True,service_ack=True);r=self.check('ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED');self.assertEqual(r['sourceRemovalStatus'],'NOT_ASSESSED')
    def test_foreign_writer_and_foreign_plant_refuse(self):
        self.reserve()
        with self.assertRaises(ValueError):assess(self.service,self.root/'intent',self.root/'plant','b'*64,self.plant.run_id)
        other=DurableStorageStore.create(self.root/'other','reconciliation.synthetic')
        with self.assertRaises(ValueError):assess(self.service,self.root/'intent',self.root/'other',self.scope,other.run_id)
    def test_bad_receipt_even_with_consistent_hash_refuses(self):
        self.complete(ack=True)
        with sqlite3.connect(self.intent.path) as db:db.execute('UPDATE intent SET receipt=?,receipt_sha=?',(json.dumps({'wrong':True}),digest({'wrong':True})))
        with self.assertRaisesRegex(ValueError,'receipt/readback'):self.run_assessment()
    def test_service_ack_join_corruption_refuses(self):
        self.complete(ack=True,service_ack=True);self.events[-1]['journalHeadSHA256']='f'*64;self.save_service('ACKNOWLEDGED')
        with self.assertRaisesRegex(ValueError,'Service ACK'):self.run_assessment()
    def test_missing_database_never_reseeds(self):
        missing=self.root/'missing';missing.mkdir(mode=0o700)
        with self.assertRaises(ValueError):assess(missing,self.root/'intent',self.root/'plant',self.scope,self.plant.run_id)
        self.assertFalse((missing/'simulation.sqlite3').exists())
    def test_read_locks_refuse_concurrent_service_writer(self):
        import operating_reconciliation as module
        real=module.evaluate;blocked=[]
        def evaluate(*a,**kw):
            with sqlite3.connect(self.service/'simulation.sqlite3',timeout=0) as db:
                db.execute('BEGIN IMMEDIATE');db.execute("UPDATE service SET stage='RETIRED'")
                with self.assertRaises(sqlite3.OperationalError):db.commit()
                db.rollback();blocked.append(True)
            return real(*a,**kw)
        with patch.object(module,'evaluate',side_effect=evaluate):self.check('EMPTY_INTENT_UNRESOLVED')
        self.assertEqual(blocked,[True])
    def test_retired_service_is_not_an_interrupted_scope(self):
        self.save_service('RETIRED')
        with self.assertRaises(ValueError):self.run_assessment()
    def test_changed_command_join_refuses(self):
        self.reserve();self.events[1]['command']={**self.command,'id':'other'};self.save_service('ACTION_PENDING')
        with self.assertRaises(ValueError):self.run_assessment()


if __name__=='__main__':unittest.main()
