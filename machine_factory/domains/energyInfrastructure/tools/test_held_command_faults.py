import tempfile,time,unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from authenticated_observation_ingress import WriterGrant
from authority_bootstrap import AuthorityBootstrap
from writer_authority import WriterAuthority
from held_command_faults import HELD_CASES,inject_held_loss,validate_held,specification
from test_tls_native_worker import RESULT
class HeldCommandTests(unittest.TestCase):
    def owner_fixture(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);directory=Path(temporary.name)
        authority=WriterAuthority.create_test_only(directory/'authority')
        scope={'inboxId':'00000000-0000-0000-0000-000000000001','configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'held.command.1','sourcePins':{'tools/test.py':'c'*64}}
        identity=authority.enroll_test_only(scope);path=directory/'bootstrap';pin=AuthorityBootstrap.provision_test_only(path,authority)
        boot=AuthorityBootstrap(path,pin,directory/'authority');handle=boot.scoped_ingress(scope)
        grant=WriterGrant(scope['inboxId'],scope['configurationSHA256'],scope['certificateSHA256'],scope['epoch'],tuple(scope['sourcePins'].items()),1000,time.monotonic()+60,handle,identity)
        worker=SimpleNamespace(_owner=grant.durable_active);core=SimpleNamespace(_members={'lsp':SimpleNamespace(member=worker),'go':SimpleNamespace(member=SimpleNamespace(_owner=grant.durable_active))})
        return authority,scope,grant,worker,core
    def test_actual_held_revocation_survives_exception_and_reopen(self):
        authority,scope,grant,worker,core=self.owner_fixture();fault=inject_held_loss(HELD_CASES[0],core,grant)
        self.assertTrue(worker._owner());self.assertTrue(worker._owner())
        with self.assertRaises(RuntimeError):
            with authority.execution_fence(grant.enrollment_id,scope):
                self.assertTrue(worker._owner());self.assertFalse(worker._owner());raise RuntimeError('plant-like rollback')
        self.assertEqual(fault['ownerChecks'],4);self.assertTrue(fault['authorityFenceHeld']);self.assertFalse(fault['activeInHeldAfterRevocation'])
        reopened=WriterAuthority(authority.path.parent,authority.authority_id);self.assertFalse(reopened.is_active(grant.enrollment_id,scope))
    def test_final_voter_revocation_waits_for_both_protected_checks(self):
        authority,scope,grant,worker,core=self.owner_fixture();fault=inject_held_loss(HELD_CASES[1],core,grant)
        self.assertTrue(worker._owner());self.assertTrue(worker._owner())
        with self.assertRaises(RuntimeError):
            with authority.execution_fence(grant.enrollment_id,scope):
                for _ in range(3):self.assertTrue(worker._owner())
                self.assertFalse(worker._owner());raise RuntimeError('post-update rollback')
        self.assertEqual(fault['ownerChecks'],6);self.assertFalse(grant.durable_active())

    def test_final_follower_revocation_preserves_voter_owner_hook(self):
        authority,scope,grant,worker,core=self.owner_fixture();original=worker._owner
        follower=core._members['go'].member;fault=inject_held_loss(HELD_CASES[2],core,grant)
        self.assertIs(worker._owner,original)
        self.assertTrue(follower._owner());self.assertTrue(follower._owner())
        with self.assertRaises(RuntimeError):
            with authority.execution_fence(grant.enrollment_id,scope):
                for _ in range(3):self.assertTrue(follower._owner())
                self.assertFalse(follower._owner());raise RuntimeError('follower refused')
        self.assertEqual(fault['targetMember'],'go');self.assertFalse(grant.durable_active())

    def test_fault_cannot_revoke_without_declared_execution_fence(self):
        authority,scope,grant,worker,core=self.owner_fixture();fault=inject_held_loss(HELD_CASES[0],core,grant)
        for _ in range(3):self.assertTrue(worker._owner())
        with self.assertRaises(ValueError):worker._owner()
        self.assertTrue(grant.durable_active());self.assertFalse(fault['revocationPerformed'])
        with self.assertRaises(ValueError):specification('invented')
    def fixture(self):
        case=HELD_CASES[0];fault={'ownerChecks':4,'targetMember':'lsp','authorityFenceHeld':True,'heldConnectionInTransaction':True,'activeBeforeRevocation':True,'revocationPerformed':True,'activeInHeldAfterRevocation':False}
        outcome={'injection':fault,'adapterCalls':1,'sensorReads':1,'acceptedSensorSequence':1,'intent':'PENDING','plantUnchanged':True,'fanoutRevoked':True,'durableOwnerActive':False,'reopenedOwnerActive':False,'breaker':'CLOSED','regrant':'REFUSED','capabilityReplay':'REFUSED','transactionAudit':[{'event':'BEGIN'},{'event':'ROLLED_BACK'}],'qualification':{'delivery':{'nativeResult':{'simulationCallbacks':2}}}}
        native={**RESULT,'ingested':False,'simulationCallbacks':4}
        denied={**native,'simulationInvoked':False,'simulationCallbacks':3,'reason':'OWNER_INVALID_AT_USE'}
        trace=[{'nativeScopeSequence':1,'member':m,'method':'attempt_simulation','result':dict(native if m=='cpp' else denied)} for m in ('cpp','lsp','scala')]
        audit={case:[{'result':'REFUSED','voterDecision':None,'followerResults':{},'followersVote':False}]}
        cases={case:outcome}
        for ordinal,extra in enumerate(HELD_CASES[1:],2):
            member,trigger,reads=specification(extra);item=deepcopy(outcome)
            item['injection'].update(targetMember=member,ownerChecks=trigger)
            item.update(sensorReads=reads,acceptedSensorSequence=reads,transactionAudit=[{'event':'BEGIN','beforeJournalSHA256':'a'*64},{'event':'CANDIDATE_UPDATED','candidateSHA256':'b'*64,'transactionReadbackMatched':True},{'event':'ROLLED_BACK'}])
            cases[extra]=item;positive={**native,'simulationCallbacks':2+reads+1};negative={**denied,'simulationCallbacks':2+reads}
            members=('cpp','lsp','scala','rust','go') if member=='go' else ('cpp','lsp','scala')
            trace.extend({'nativeScopeSequence':ordinal,'member':m,'method':'attempt_simulation','result':dict(positive if (m!='go' if member=='go' else m=='cpp') else negative)} for m in members)
            audit[extra]=deepcopy(audit[case])
            if member=='go':audit[extra][-1].update(voterDecision={**positive,'requiredMembers':['cpp','lsp','scala'],'memberResults':{m:dict(positive) for m in ('cpp','lsp','scala')}},followerResults={'rust':dict(positive),'go':dict(negative)})
        return {'cases':cases},trace,audit
    def test_wrong_stage_owner_state_or_follower_use_cannot_pass(self):
        report,trace,audit=self.fixture();validate_held(report,trace,audit)
        for mutation in [lambda o:o.update(reopenedOwnerActive=True),lambda o:o.update(sensorReads=2),lambda o:o['transactionAudit'].insert(1,{'event':'CANDIDATE_UPDATED'})]:
            changed=deepcopy(report);mutation(changed['cases'][HELD_CASES[0]])
            with self.assertRaises(ValueError):validate_held(changed,trace,audit)
        changed=deepcopy(trace);changed.append({**changed[-1],'member':'rust'})
        with self.assertRaises(ValueError):validate_held(report,changed,audit)
if __name__=='__main__':unittest.main()
