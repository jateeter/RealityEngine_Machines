import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from durable_storage import ROOT, DurableStorageStore
from independent_protection import IndependentProtection
from prepared_storage_adapter import PreparedProtectedStorageAdapter

class PreparedAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        raw=(ROOT/'assets/storage-device-opening-profile.json').read_bytes()
        selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(raw).hexdigest()}
        self.store=DurableStorageStore.create(Path(self.temp.name)/'plant','prepared.adapter',selector)
        self.state=self.store.state_token()['expectedStateSHA256']
        self.command={'id':'scoped-ramp-charge','storagePowerKw':'-1','expectedStateSHA256':self.state}
        self.sample={'observedAtMs':0,'stateSHA256':self.state,'quality':'GOOD','voltageV':'230','frequencyHz':'60',
                     'storedEnergyKWh':'3.6','storagePowerKw':'-4','pccImportKw':'6','controllerAvailable':True,'communicationsAvailable':True}
        self.adapter=PreparedProtectedStorageAdapter(self.store,IndependentProtection(),lambda:dict(self.sample),lambda:0)
        self.before=self.store.export()

    def test_preparation_readonly_and_actual_commit_restart(self):
        self.adapter.prepare(self.command);self.assertEqual(self.store.export(),self.before)
        result=self.adapter.execute(self.command,lambda:True)
        self.assertEqual([e['event'] for e in self.adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','COMMITTED'])
        self.assertTrue(self.adapter.transaction_audit[1]['transactionReadbackMatched'])
        self.assertNotEqual(self.adapter.transaction_audit[0]['beforeJournalSHA256'],self.adapter.transaction_audit[1]['candidateSHA256'])
        self.assertEqual(result['after']['storedEnergyKWh'],'3.825000')
        self.assertEqual(result['after']['energy']['rawImported'],1675000)
        reopened=DurableStorageStore(self.store.path.parent,self.store.run_id)
        self.assertEqual(reopened.observe(),result['after'])
        with self.assertRaises(ValueError):self.adapter.execute(self.command,lambda:True)

    def test_second_authorization_refusal_rolls_back_update(self):
        self.adapter.prepare(self.command);calls=[]
        def authorize():calls.append(1);return len(calls)==1
        with self.assertRaises(ValueError):self.adapter.execute(self.command,authorize)
        self.assertEqual([e['event'] for e in self.adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK'])
        self.assertTrue(self.adapter.transaction_audit[1]['transactionReadbackMatched'])
        self.assertEqual(len(calls),2);self.assertEqual(self.store.export(),self.before)
        with self.assertRaises(ValueError):self.adapter.execute(self.command,lambda:True)

    def test_stale_prefix_cannot_overwrite_committed_state(self):
        self.adapter.prepare(self.command)
        self.store.step({**self.command,'id':'other-writer'})
        changed=self.store.export()
        with self.assertRaises(ValueError):self.adapter.execute(self.command,lambda:self.fail('Stale prefix reached authorization'))
        self.assertEqual(self.store.export(),changed)

    def test_changed_command_and_source_refused(self):
        self.adapter.prepare(self.command)
        with self.assertRaises(ValueError):self.adapter.execute({**self.command,'storagePowerKw':'2'},lambda:True)
        self.assertEqual(self.store.export(),self.before)
        adapter=PreparedProtectedStorageAdapter(self.store,IndependentProtection(),lambda:dict(self.sample),lambda:0)
        adapter.prepare(self.command)
        with patch('prepared_storage_adapter.source_snapshot',return_value={}),self.assertRaises(ValueError):
            adapter.execute(self.command,lambda:True)
        self.assertEqual(self.store.export(),self.before)

    def test_late_protection_fault_rolls_back_and_latches(self):
        samples=[]
        def sensor():samples.append(1);return {**self.sample,'frequencyHz':'60' if len(samples)==1 else '61'}
        adapter=PreparedProtectedStorageAdapter(self.store,IndependentProtection(),sensor,lambda:0)
        adapter.prepare(self.command)
        with self.assertRaises(ValueError):adapter.execute(self.command,lambda:True)
        self.assertEqual(self.store.export(),self.before)
        self.assertTrue(adapter.protection_results[-1]['tripLatched'])

    def test_unprepared_adapter_cannot_execute(self):
        with self.assertRaises(ValueError):self.adapter.execute(self.command,lambda:True)
        self.assertEqual(self.store.export(),self.before)

    def test_source_change_after_update_rolls_back(self):
        from prepared_storage_adapter import source_snapshot
        self.adapter.prepare(self.command);calls=[]
        def changed():calls.append(1);return source_snapshot() if len(calls)==1 else {}
        with patch('prepared_storage_adapter.source_snapshot',side_effect=changed),self.assertRaises(ValueError):
            self.adapter.execute(self.command,lambda:True)
        self.assertEqual(len(calls),2);self.assertEqual(self.store.export(),self.before)

if __name__=='__main__':unittest.main()
