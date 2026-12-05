"""Real durable component checks; full five-runtime evidence is separate."""
from copy import deepcopy
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from command_intent_store import CommandIntentStore
from durable_storage import ROOT,DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from restarted_continuation import inspect_continuation,read_capability
from scoped_simulation_command import prepare_committed_continuation,prepare_initialized_ramp

class ContinuationTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.root/'plant','continuation.component',{
            'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json',
            'profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        self.opening=self.plant.export();self.opening_state=self.plant.state_token()['expectedStateSHA256']
        self.plant.step({'id':'scoped-recovery-charge','storagePowerKw':'-1','expectedStateSHA256':self.opening_state})
        self.state=self.plant.state_token()['expectedStateSHA256'];self.journal=self.plant.export()
        self.adapter=PreparedProtectedStorageAdapter(self.plant,DurableProtection.create(self.root/'relay',plant_binding(self.plant)),
            lambda: (_ for _ in ()).throw(AssertionError('Preparation must not read a sensor')),lambda:123)

    def test_profile_is_bound_to_committed_state_and_preserves_opening_guard(self):
        profile=prepare_committed_continuation(self.adapter,self.state,journal_sha(self.journal))
        self.assertEqual(profile.command()['id'],'scoped-restart-continuation-charge')
        self.adapter.prepare(profile.command());self.assertEqual(self.plant.export(),self.journal)
        with self.assertRaises(ValueError):prepare_initialized_ramp(self.adapter,self.state)
        for state,sha in [(self.opening_state,journal_sha(self.journal)),(self.state,journal_sha(self.opening)),(self.state,'0'*64)]:
            with self.subTest(state=state,sha=sha),self.assertRaises(ValueError):
                prepare_committed_continuation(self.adapter,state,sha)

    def test_only_first_committed_charge_can_prepare_continuation(self):
        profile=prepare_committed_continuation(self.adapter,self.state,journal_sha(self.journal))
        self.plant.step(profile.command())
        with self.assertRaises(ValueError):
            prepare_committed_continuation(self.adapter,self.plant.state_token()['expectedStateSHA256'],journal_sha(self.plant.export()))
        self.assertEqual(self.plant.observe()['storedEnergyKWh'],'4.050000')

    def request(self):
        old=CommandIntentStore.create(self.root/'old','a'*64);new=CommandIntentStore.create(self.root/'new','b'*64)
        old_record={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':'scoped-restart-pending-charge','storagePowerKw':'-1','expectedStateSHA256':self.state}}
        old.reserve(old_record)
        profile=prepare_committed_continuation(self.adapter,self.state,journal_sha(self.journal));record={**old_record,'command':profile.command()}
        receipt=self.plant.step(record['command']);new.reserve(record)
        new.acknowledge(record,{'beforeStateSHA256':self.state,'receipt':receipt,'after':receipt['observation']})
        return {'plantDirectory':str(self.plant.path.parent),'runId':self.plant.run_id,'journalSHA256':journal_sha(self.plant.export()),
            'old':{'ledgerDirectory':str(old.path.parent),'writerRevision':old.scope,'intent':old.inspect()},
            'new':{'ledgerDirectory':str(new.path.parent),'writerRevision':new.scope,'intent':new.inspect()}}

    def test_fresh_inspector_preserves_pending_and_ack_with_idempotent_component_readback(self):
        request=self.request();before=self.plant.export()
        script=ROOT/'tools/restarted_continuation.py'
        child=subprocess.run([sys.executable,str(script),'--inspect'],input=json.dumps(request),capture_output=True,text=True,timeout=30)
        self.assertEqual(child.returncode,0,child.stderr);result=json.loads(child.stdout)
        self.assertNotEqual(result['pid'],os.getpid());self.assertEqual(result['parentPid'],os.getpid())
        self.assertTrue(result['oldPendingPreserved']);self.assertTrue(result['componentDuplicateReplayed'])
        self.assertFalse(result['newCommandDispatched']);self.assertEqual(self.plant.export(),before)

    def test_inspector_refuses_stale_journal_and_changed_ack_commitments(self):
        request=self.request();before=self.plant.export()
        for mutate in (lambda r:r.update(journalSHA256='0'*64),lambda r:r['new']['intent'].update(receiptSHA256='0'*64)):
            bad=deepcopy(request);mutate(bad)
            with self.assertRaises(ValueError):inspect_continuation(bad)
        self.assertEqual(self.plant.export(),before)

    def test_old_capability_handoff_rejects_links_public_permissions_and_oversize(self):
        p=self.root/'private.capability';p.write_text('{"token":"old"}');p.chmod(0o600)
        self.assertEqual(read_capability(p),{'token':'old'})
        link=self.root/'link.capability';link.symlink_to(p)
        with self.assertRaises(OSError):read_capability(link)
        p.chmod(0o644)
        with self.assertRaises(ValueError):read_capability(p)
        p.chmod(0o600);p.write_bytes(b'x'*4097)
        with self.assertRaises(ValueError):read_capability(p)

if __name__=='__main__':unittest.main()
