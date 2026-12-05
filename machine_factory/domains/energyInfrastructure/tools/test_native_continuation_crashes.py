"""Durable classification/fork checks; native execution evidence is a separate run."""
from copy import deepcopy
import hashlib,json,tempfile,unittest
from pathlib import Path
from durable_storage import ROOT,DurableStorageStore,encode,evaluate
from fenced_storage_adapter import plant_binding
from native_continuation_crashes import clone_committed_plant,classify_journal,load_checkpoint
from process_reconciliation import journal_sha

class NativeCrashStorageTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.root/'plant','native.crash.component',{
            'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json',
            'profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        self.plant.step({'id':'scoped-recovery-charge','storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']})
        self.before=self.plant.export()
        self.record={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':'scoped-restart-continuation-charge',
            'storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}}
        self.candidate=evaluate(self.plant.run_id,'STEP',self.before,self.record['command'])

    def test_sqlite_fork_preserves_prefix_with_separate_identity_and_no_original_write(self):
        fork=clone_committed_plant(self.plant,self.root/'fork')
        self.assertEqual(fork.export(),self.before);self.assertNotEqual(plant_binding(fork),plant_binding(self.plant))
        fork.step(self.record['command'])
        self.assertEqual(len(fork.export()['events']),2);self.assertEqual(self.plant.export(),self.before)

    def test_fork_refuses_two_event_source_instead_of_silently_reseeding(self):
        self.plant.step(self.record['command'])
        with self.assertRaises(ValueError):clone_committed_plant(self.plant,self.root/'fork')

    def test_before_commit_requires_exact_existing_prefix_and_no_new_effect(self):
        candidate=journal_sha(self.candidate['journal'])
        self.assertEqual(classify_journal(self.before,self.plant.export(),'before-commit',self.record,candidate),
            'NO_NEW_COMMITTED_PLANT_EFFECT')
        self.plant.step(self.record['command'])
        with self.assertRaises(ValueError):classify_journal(self.before,self.plant.export(),'before-commit',self.record,candidate)

    def test_after_commit_requires_exact_new_candidate_payload_and_receipt(self):
        receipt=self.plant.step(self.record['command']);after=self.plant.export()
        receipt_sha=hashlib.sha256(encode(receipt).encode()).hexdigest();candidate=journal_sha(self.candidate['journal'])
        self.assertEqual(classify_journal(self.before,after,'after-commit-before-ack',self.record,candidate,receipt_sha),
            'NEW_COMMIT_UNACKNOWLEDGED_QUARANTINED')
        for mutate in (lambda d:d['events'][-1]['payload'].update(storagePowerKw='2'),
                       lambda d:d['events'][0].update(previousSHA256='0'*64),
                       lambda d:d['events'][-1]['receipt'].update(replayed=True)):
            bad=deepcopy(after);mutate(bad)
            with self.assertRaises(ValueError):classify_journal(self.before,bad,'after-commit-before-ack',self.record,candidate,receipt_sha)
        with self.assertRaises(ValueError):classify_journal(self.before,after,'after-commit-before-ack',self.record,candidate,'0'*64)

    def test_after_commit_refuses_an_unchanged_plant_even_with_a_pending_intent(self):
        with self.assertRaises(ValueError):
            classify_journal(self.before,self.before,'after-commit-before-ack',self.record,journal_sha(self.before),'0'*64)
        self.assertEqual(self.plant.export(),self.before)

    def test_checkpoint_rejects_changed_bytes_public_permissions_and_symlinks(self):
        path=self.root/'checkpoint.json';path.write_text(json.dumps({'fixture':'private checkpoint integrity only'}));path.chmod(0o600)
        sha=hashlib.sha256(path.read_bytes()).hexdigest();self.assertEqual(load_checkpoint(path,sha)['fixture'],'private checkpoint integrity only')
        with self.assertRaises(ValueError):load_checkpoint(path,'0'*64)
        path.chmod(0o644)
        with self.assertRaises(ValueError):load_checkpoint(path,sha)
        path.chmod(0o600);link=self.root/'link.json';link.symlink_to(path)
        with self.assertRaises(OSError):load_checkpoint(link,sha)

if __name__=='__main__':unittest.main()
