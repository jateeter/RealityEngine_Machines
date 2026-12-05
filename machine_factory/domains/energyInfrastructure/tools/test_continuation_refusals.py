"""Real durable quarantine checks; native fault proof comes from the separate matrix."""
import hashlib,tempfile,unittest
from pathlib import Path
from command_intent_store import CommandIntentStore
from continuation_refusals import assert_pending_prefix
from durable_storage import ROOT,DurableStorageStore
from fenced_storage_adapter import plant_binding

class RefusalQuarantineTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.root/'plant','continuation.refusal.component',{
            'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json',
            'profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        self.plant.step({'id':'scoped-recovery-charge','storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']})
        self.before=self.plant.export();self.ledger=CommandIntentStore.create(self.root/'intent','a'*64)
        self.record={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':'scoped-restart-continuation-charge',
            'storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}}

    def test_reopened_pending_reservation_preserves_exact_committed_prefix(self):
        self.ledger.reserve(self.record)
        fresh_plant=DurableStorageStore(self.plant.path.parent,self.plant.run_id)
        fresh_ledger=CommandIntentStore(self.ledger.path.parent,self.ledger.scope)
        assert_pending_prefix(fresh_plant,fresh_ledger,self.before,self.record)
        self.assertEqual(self.plant.export(),self.before);self.assertIsNone(fresh_ledger.inspect()['receiptSHA256'])

    def test_missing_reservation_cannot_count_as_a_fenced_refusal(self):
        with self.assertRaises(ValueError):assert_pending_prefix(self.plant,self.ledger,self.before,self.record)

    def test_a_new_event_cannot_be_reported_as_refused_even_when_intent_is_pending(self):
        self.ledger.reserve(self.record);self.plant.step(self.record['command'])
        with self.assertRaises(ValueError):assert_pending_prefix(self.plant,self.ledger,self.before,self.record)

    def test_acknowledgement_cannot_be_hidden_by_unchanged_plant(self):
        self.ledger.reserve(self.record);self.ledger.acknowledge(self.record,{'fixture':'component ACK, no native claim'})
        with self.assertRaises(ValueError):assert_pending_prefix(self.plant,self.ledger,self.before,self.record)

    def test_foreign_plant_binding_is_not_a_refusal_of_this_plant(self):
        wrong={**self.record,'plantBindingSHA256':'0'*64};self.ledger.reserve(wrong)
        with self.assertRaises(ValueError):assert_pending_prefix(self.plant,self.ledger,self.before,wrong)

    def test_pending_slot_and_scope_stay_consumed_after_reopen(self):
        self.ledger.reserve(self.record);fresh=CommandIntentStore(self.ledger.path.parent,self.ledger.scope)
        for record in (self.record,{**self.record,'command':{**self.record['command'],'id':'replacement'}}):
            with self.assertRaises(ValueError):fresh.reserve(record)
        with self.assertRaises(ValueError):CommandIntentStore(self.ledger.path.parent,'b'*64)
        assert_pending_prefix(self.plant,fresh,self.before,self.record)

if __name__=='__main__':unittest.main()
