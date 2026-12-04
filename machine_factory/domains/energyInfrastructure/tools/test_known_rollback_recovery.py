import hashlib,tempfile,time,unittest
from copy import deepcopy
from pathlib import Path
from authenticated_observation_ingress import WriterGrant
from writer_authority import WriterAuthority
from command_intent_store import CommandIntentStore
from durable_storage import ROOT,DurableStorageStore
from fenced_storage_adapter import plant_binding
from known_rollback_recovery import RECOVERY_CASE,RECOVERY_COMMAND,remember_rollback,reopen_rollback,validate_recovery,probe_pending_quarantine,probe_acknowledged_restart
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from independent_protection import IndependentProtection
from scoped_simulation_command import prepare_recovery_ramp
class RecoveryStorageTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.directory=Path(temporary.name)
        authority=WriterAuthority.create_test_only(self.directory/'authority');self.authority=authority
        scope={'inboxId':'00000000-0000-0000-0000-000000000001','configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'recovery.1','sourcePins':{'tools/test.py':'c'*64}}
        identity=authority.enroll_test_only(scope)
        self.grant=WriterGrant(scope['inboxId'],scope['configurationSHA256'],scope['certificateSHA256'],scope['epoch'],tuple(scope['sourcePins'].items()),1000,time.monotonic()+60,authority,identity)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.directory/'plant','recovery.test',{'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        self.before=self.plant.export();self.ledger=CommandIntentStore.create(self.directory/'intent',self.grant.revision())
        self.ledger.reserve({'plantBindingSHA256':plant_binding(self.plant),'command':{'id':'scoped-ramp-charge','storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}})
    def test_only_revoked_pending_exact_plant_can_be_reopened(self):
        with self.assertRaises(ValueError):remember_rollback(self.plant,self.ledger,self.grant,self.before,'held')
        self.authority.revoke(self.grant.enrollment_id)
        prior=remember_rollback(self.plant,self.ledger,self.grant,self.before,'held');self.assertEqual(reopen_rollback(prior).export(),self.before)
        changed={**prior,'before':{}}
        with self.assertRaises(ValueError):reopen_rollback(changed)
        self.assertEqual(self.ledger.inspect()['state'],'PENDING')
    def test_reopened_pending_reservations_and_scope_swap_are_refused(self):
        self.authority.revoke(self.grant.enrollment_id)
        prior=remember_rollback(self.plant,self.ledger,self.grant,self.before,'held')
        fresh=CommandIntentStore.create(self.directory/'fresh','d'*64)
        command={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':RECOVERY_COMMAND,'storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}}
        receipt=self.plant.step(command['command']);fresh.reserve(command);fresh.acknowledge(command,receipt)
        result=probe_pending_quarantine(prior,self.plant,fresh)
        self.assertEqual(len(result['refused']),3);self.assertEqual(self.ledger.inspect()['state'],'PENDING');self.assertEqual(fresh.inspect()['state'],'ACKNOWLEDGED')

    def test_reopened_ack_component_replay_has_no_second_event_or_receipt_rewrite(self):
        self.authority.revoke(self.grant.enrollment_id);prior=remember_rollback(self.plant,self.ledger,self.grant,self.before,'held')
        fresh=CommandIntentStore.create(self.directory/'fresh','d'*64)
        command={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':RECOVERY_COMMAND,'storagePowerKw':'-1','expectedStateSHA256':self.plant.state_token()['expectedStateSHA256']}}
        receipt=self.plant.step(command['command']);fresh.reserve(command);fresh.acknowledge(command,receipt)
        result=probe_acknowledged_restart(prior,self.plant,fresh)
        self.assertTrue(result['componentDuplicateReplayed']);self.assertEqual(result['committedEventCount'],1)
        self.assertEqual(result['beforeJournalSHA256'],result['afterJournalSHA256']);self.assertFalse(result['pendingCommandExecuted'])

    def test_new_profile_has_a_distinct_command_and_no_preparation_effect(self):
        adapter=PreparedProtectedStorageAdapter(self.plant,IndependentProtection(),lambda:None,lambda:0)
        profile=prepare_recovery_ramp(adapter,self.plant.state_token()['expectedStateSHA256'])
        self.assertEqual(profile.command()['id'],RECOVERY_COMMAND);self.assertNotEqual(profile.command()['id'],self.ledger.command()['command']['id']);self.assertEqual(self.plant.export(),self.before)
class RecoveryEvidenceTests(unittest.TestCase):
    def fixture(self):
        old={'state':'PENDING'};new={'state':'ACKNOWLEDGED'}
        origin={'result':'REFUSED','plantUnchanged':True,'intent':'PENDING','intentSnapshot':old,'journal':{'runId':'same'},'transactionAudit':[{'event':'ROLLED_BACK'}],'qualification':{'delivery':{'grantRevision':'old'}}}
        proof={'originCase':'held','oldIntent':old,'newIntent':new,'oldWriterRevision':'old','newWriterRevision':'new','oldOwnerActive':False,'newOwnerActive':True,'oldCommandId':'scoped-ramp-charge','newCommandId':RECOVERY_COMMAND,'committedEventCount':1,'oldPendingResubmitted':False}
        quarantine={'result':'PASS','refused':['same-command','replacement-command','new-scope-on-old-ledger'],'oldIntent':old,'newIntent':new,'plantUnchanged':True,'gatewayCalls':0,'adapterCalls':0,'pendingCommandExecuted':False}
        restarted={'result':'PASS','componentDuplicateReplayed':True,'conflictingPayload':'REFUSED','acknowledgementRewrite':'REFUSED','beforeJournalSHA256':'hash','afterJournalSHA256':'hash','committedEventCount':1,'acknowledgedIntent':new,'oldPendingIntent':old,'nativeAuthorizationPerformed':False,'pendingCommandExecuted':False}
        recovered={'acknowledgedRestart':restarted,'pendingQuarantine':quarantine,'result':'PASS','intent':'ACKNOWLEDGED','adapterCalls':1,'intentSnapshot':new,'journal':{'runId':'same','headSHA256':'head'},'qualification':{'delivery':{'grantRevision':'new'}},'recovery':proof}
        return {'cases':{'held':origin,RECOVERY_CASE:recovered},'recoveryAccounting':{'result':'PASS','checks':{'bound':True},'allocation':{'journalHeadSHA256':'head'}}},[],{RECOVERY_CASE:[{'result':'AGREES','followersVote':False} for _ in range(7)]}
    def test_old_scope_pending_or_journal_cannot_be_replaced(self):
        report,trace,audit=self.fixture();validate_recovery(report,trace,audit)
        for mutation in [lambda c:c['recovery'].update(oldOwnerActive=True),lambda c:c['recovery'].update(newCommandId='scoped-ramp-charge'),lambda c:c['recovery'].update(oldIntent={'state':'ACKNOWLEDGED'}),lambda c:c['journal'].update(runId='different')]:
            changed=deepcopy(report);mutation(changed['cases'][RECOVERY_CASE])
            with self.assertRaises(ValueError):validate_recovery(changed,trace,audit)
if __name__=='__main__':unittest.main()
