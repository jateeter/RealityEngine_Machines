"""Actual durable recovery components; five-runtime qualification is verified separately."""
import hashlib,json,os,subprocess,sys,tempfile,unittest,uuid
from pathlib import Path
from authenticated_observation_ingress import source_pins
from command_intent_store import CommandIntentStore
from continuation_refusal_recoveries import RECOVERY_ID,assert_quarantined_origin,inspect_recovery
from durable_storage import ROOT,DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha,revision
from scoped_simulation_command import prepare_refusal_recovery
from writer_authority import WriterAuthority

class RefusalRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.root/'plant','refusal.recovery.component',{
            'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json',
            'profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        self.opening=self.plant.export();self.opening_state=self.plant.state_token()['expectedStateSHA256']
        self.plant.step({'id':'scoped-recovery-charge','storagePowerKw':'-1','expectedStateSHA256':self.opening_state})
        self.before=self.plant.export();self.state=self.plant.state_token()['expectedStateSHA256']
        self.old=CommandIntentStore.create(self.root/'old','a'*64)
        self.record={'plantBindingSHA256':plant_binding(self.plant),'command':{
            'id':'scoped-restart-continuation-charge','storagePowerKw':'-1','expectedStateSHA256':self.state}}
        self.old.reserve(self.record)
        self.adapter=PreparedProtectedStorageAdapter(self.plant,DurableProtection.create(self.root/'relay',plant_binding(self.plant)),
            lambda: (_ for _ in ()).throw(AssertionError('Preparation must not acquire protection samples')),lambda:123)

    def test_recovery_prepares_a_distinct_command_without_touching_old_pending_or_plant(self):
        assert_quarantined_origin(self.plant,self.old,self.record,self.state,False)
        profile=prepare_refusal_recovery(self.adapter,self.state,journal_sha(self.before));self.adapter.prepare(profile.command())
        self.assertEqual(profile.command()['id'],RECOVERY_ID);self.assertNotEqual(profile.command()['id'],self.record['command']['id'])
        self.assertEqual(self.plant.export(),self.before);self.assertEqual(self.old.inspect()['state'],'PENDING')

    def test_live_old_owner_cannot_be_used_as_a_recovery_origin(self):
        with self.assertRaises(ValueError):assert_quarantined_origin(self.plant,self.old,self.record,self.state,True)

    def test_old_record_must_match_current_state_and_same_plant_binding(self):
        for record,state in [({**self.record,'plantBindingSHA256':'0'*64},self.state),(self.record,self.opening_state)]:
            with self.assertRaises(ValueError):assert_quarantined_origin(self.plant,self.old,record,state,False)
        self.assertEqual(self.plant.export(),self.before)

    def test_acknowledged_origin_is_not_an_ambiguous_pending_refusal(self):
        self.old.acknowledge(self.record,{'kind':'COMPONENT_ONLY_ACK_FIXTURE'})
        with self.assertRaises(ValueError):assert_quarantined_origin(self.plant,self.old,self.record,self.state,False)

    def test_recovery_preparation_refuses_stale_journal_and_opening_state(self):
        for state,sha in [(self.opening_state,journal_sha(self.before)),(self.state,journal_sha(self.opening))]:
            with self.assertRaises(ValueError):prepare_refusal_recovery(self.adapter,state,sha)
        self.assertEqual(self.plant.export(),self.before)

    def test_fresh_inspector_requires_retired_scopes_and_preserves_old_pending(self):
        authority=WriterAuthority.create_test_only(self.root/'authority');entries={};ledgers={}
        for label in ('old','new'):
            scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'b'*64,'certificateSHA256':'c'*64,
                'epoch':'component.recovery.'+label,'sourcePins':dict(source_pins())}
            identity=authority.enroll_test_only(scope);rev=revision(scope,identity,authority.authority_id)
            ledger=CommandIntentStore.create(self.root/('inspection-'+label),rev);ledgers[label]=ledger
            entries[label]={'scope':scope,'enrollmentId':identity,'writerRevision':rev,'ledgerDirectory':str(ledger.path.parent)}
        ledgers['old'].reserve(self.record)
        command=prepare_refusal_recovery(self.adapter,self.state,journal_sha(self.before)).command()
        new_record={**self.record,'command':command};receipt=self.plant.step(command)
        ledgers['new'].reserve(new_record);ledgers['new'].acknowledge(new_record,{'beforeStateSHA256':self.state,'receipt':receipt,'after':receipt['observation']})
        for label in entries:entries[label]['intent']=ledgers[label].inspect()
        request={'plantDirectory':str(self.plant.path.parent),'runId':self.plant.run_id,'journalSHA256':journal_sha(self.plant.export()),
            'authorityDirectory':str(authority.path.parent),'authorityId':authority.authority_id,**entries}
        with self.assertRaises(ValueError):inspect_recovery(request)
        for label in entries:authority.revoke(entries[label]['enrollmentId'])
        before=self.plant.export();script=ROOT/'tools/continuation_refusal_recoveries.py'
        child=subprocess.run([sys.executable,str(script),'--inspect'],input=json.dumps(request),capture_output=True,text=True,timeout=30)
        self.assertEqual(child.returncode,0,child.stderr);result=json.loads(child.stdout)
        self.assertNotEqual(result['pid'],os.getpid());self.assertEqual(result['parentPid'],os.getpid())
        self.assertTrue(result['oldPendingPreserved']);self.assertTrue(result['ownerScopesRetired'])
        self.assertFalse(result['oldPendingResubmitted']);self.assertFalse(result['nativeLeaseRestored'])
        self.assertEqual(self.plant.export(),before);self.assertEqual(ledgers['old'].inspect(),entries['old']['intent'])

if __name__=='__main__':unittest.main()
