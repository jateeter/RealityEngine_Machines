"""TEST_ONLY native continuation refusal matrix; PENDING is never permission to retry."""
import json,os,subprocess,sys,time
from pathlib import Path
from authenticated_observation_ingress import WriterGrant
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from held_command_faults import HELD_CASES,inject_held_loss
from native_continuation_crashes import clone_committed_plant
from native_observation_fanout import RequiredNativeFanout,FIELDS
from observation_inbox import ObservationInbox
from process_reconciliation import build_request,journal_sha,revision
from role_separated_native import VOTERS,FOLLOWERS
from run_sunspec_peer_probe import module,environment
from scoped_simulation_command import ScopedSimulationCommand
from shared_control_failures import AUTHORITY_CASES,inject_authority_failure
from shared_follower_faults import FOLLOWER_CASES,inject
from writer_authority import WriterAuthority,_EXECUTION_FENCES

CASES=('held-required-follower-loss','held-required-follower-divergence','held-owner-revocation','native-lease-expiry')

def refusal_epoch(case,namespace):
    if case not in CASES or namespace not in ('continuation','protection'):
        raise ValueError('Explicit refusal case and fixture namespace required')
    return namespace+'.refusal.'+case


def execute_refusal(plan,core,grant,request,context):
    case=request['refusalCase'];adapter=plan['adapter'];ledger=plan['ledger'];plant=adapter.store
    if case not in CASES or not context:raise ValueError('Explicit qualified continuation refusal required')
    injection=None
    if case==CASES[3]:injection=inject_authority_failure(AUTHORITY_CASES[0],core,grant)
    if case==CASES[2]:injection=inject_held_loss(HELD_CASES[1],core,grant)
    # For the lease case, the command gets its normal fresh deadline AFTER the
    # real lease elapsed. No synthetic clocks or extended command deadlines.
    gate=ScopedSimulationCommand(core,grant,plan['profile'].state_sha256,intent_store=ledger,
        persistent_adapter=adapter,command_profile=plan['profile'])
    if case in CASES[:2]:
        original=adapter.execute;checks=[0]
        def execute(command,authorize):
            def held_check():
                nonlocal injection
                checks[0]+=1
                if checks[0]==2:
                    authority=WriterAuthority(Path(request['authorityDirectory']),grant.authority.authority_id)
                    held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
                    if (held is None or not held.in_transaction or plan['sequence'][0]!=2
                            or [e['event'] for e in adapter.transaction_audit]!=['BEGIN','CANDIDATE_UPDATED']
                            or not adapter.transaction_audit[1]['transactionReadbackMatched']
                            or len(core.audit)!=4 or not grant.durable_active() or time.monotonic()>=gate._deadline):
                        raise ValueError('Follower fault missed actual held candidate boundary')
                    injection=inject(FOLLOWER_CASES[0 if case==CASES[0] else 1],core)
                    injection.update({'beforeCommandConstruction':False,'authorityFenceHeld':True,
                        'afterCandidateReadback':True,'protectionReadsAtFault':plan['sequence'][0]})
                return authorize()
            return original(command,held_check)
        adapter.execute=execute
    try:gate.execute(gate.capability())
    except (OSError,ValueError) as error:
        failure={'errorType':type(error).__name__,'error':str(error),
            'commandDeadlineExpired':time.monotonic()>=gate._deadline,'grantExpired':time.monotonic()>=grant.expires_monotonic}
    else:raise ValueError('Declared native fault authorized continuation')
    before_replay=ledger.inspect()
    try:gate.execute(gate.capability())
    except ValueError as error:
        if str(error)!='Command capability already consumed':raise
    else:raise ValueError('Refused continuation gateway reused')
    active=grant.durable_active();regrant='NOT_ATTEMPTED_ACTIVE_OWNER_NATIVE_LEASE_ONLY'
    if case!=CASES[3]:
        boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))
        inbox=ObservationInbox(Path(context['inboxDirectory']),context['inboxConfiguration'])
        try:WriterGrant.issue_test_only(inbox,boot.scoped_ingress(grant.scope()),lease_ms=1000)
        except ValueError:regrant='REFUSED'
        else:raise ValueError('Revoked continuation writer regranted')
    assert_pending_prefix(plant,ledger,plan['before'],gate._intent_record())
    if ledger.inspect()!=before_replay:raise ValueError('Consumed gateway changed intent')
    outcome={'result':'REFUSED','case':case,'injection':injection,'failure':failure,
        'adapterCalls':gate.adapter_calls,'sensorReads':plan['sequence'][0],
        'transactionAudit':adapter.transaction_audit,'protectionResults':adapter.protection_results,
        'protectionTransports':plan['transports'],'nativeAudit':core.audit,'nativeContext':context,
        'coreRevoked':core._revoked,'ownerActiveAfterRefusal':active,'regrant':regrant,
        'plantUnchanged':True,'intent':ledger.inspect(),'record':ledger.command(),
        'gatewayReplay':'REFUSED','beforeJournalSHA256':journal_sha(plan['before']),
        'capabilityMinted':True,'commandDispatched':False,'followersVote':False}
    proof=plan['work']/'refusal-proof.json';proof.write_text(json.dumps(outcome,indent=2)+'\n');proof.chmod(0o600)
    validate_native_refusal(outcome)
    return outcome

def assert_pending_prefix(plant,ledger,before,record):
    intent=ledger.inspect()
    if (plant.export()!=before or len(before['events'])!=1 or intent is None
            or intent['state']!='PENDING' or intent['receiptSHA256'] is not None or ledger.command()!=record
            or record['plantBindingSHA256']!=plant_binding(plant)):
        raise ValueError('Refused continuation changed committed prefix or pending command')

def validate_native_refusal(outcome):
    case=outcome['case'];lease=case==CASES[3];audit=outcome['nativeAudit'];context=outcome['nativeContext']
    if case not in CASES:raise ValueError('Unknown continuation refusal')
    if (len(audit)!=(3 if lease else 5) or any(e['result']!='AGREES' for e in audit[:-1])
            or any(e['voters']!=list(VOTERS) or e['followers']!=list(FOLLOWERS) or e['followersVote'] is not False for e in audit)
            or context['cold']['simulationInvoked'] or context['cold']['simulationCallbacks']!=0
            or not context['qualification']['signatureVerified'] or not context['qualification']['nativeResult']['simulationInvoked']
            or outcome['failure']['commandDeadlineExpired'] or outcome['failure']['grantExpired']
            or outcome['ownerActiveAfterRefusal'] is not lease or outcome['coreRevoked'] is not (not lease)
            or outcome['adapterCalls']!=(0 if lease else 1) or outcome['sensorReads']!=(0 if lease else 2)
            or outcome['gatewayReplay']!='REFUSED' or outcome['intent']['state']!='PENDING'):
        raise ValueError('Native continuation refusal scope, deadline or owner boundary differs')
    events=[e['event'] for e in outcome['transactionAudit']]
    if events!=([] if lease else ['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK']):raise ValueError('Refusal missed speculative rollback')
    if not lease:
        update=outcome['transactionAudit'][1]
        if (not update['transactionReadbackMatched'] or update['candidateSHA256']==outcome['beforeJournalSHA256']
                or outcome['regrant']!='REFUSED' or len(outcome['protectionResults'])!=2
                or any(not e['allowSimulatedDispatch'] for e in outcome['protectionResults'])):
            raise ValueError('Held refusal lacks actual protected speculative candidate')
    last=audit[-1];baseline=context['qualification']['nativeResult']['simulationCallbacks'];fault=outcome['injection']
    if case==CASES[2]:
        terminal=context['trace'][-3:]
        if (last['result']!='REFUSED' or last['voterDecision'] is not None or last['followerResults']
                or fault['ownerChecks']!=6 or not fault['authorityFenceHeld'] or not fault['heldConnectionInTransaction']
                or not fault['activeBeforeRevocation'] or not fault['revocationPerformed'] or fault['activeInHeldAfterRevocation'] is not False
                or [e['member'] for e in terminal]!=list(VOTERS)):
            raise ValueError('Held owner loss did not stop at the voting boundary')
        results=[RequiredNativeFanout.validate(e['result']) for e in terminal]
        if (not results[0]['simulationInvoked'] or results[0]['simulationCallbacks']!=baseline+3
                or any(e['simulationInvoked'] or e['simulationCallbacks']!=baseline+2 or e['reason']!='OWNER_INVALID_AT_USE' for e in results[1:])):
            raise ValueError('Held owner loss lacks actual partial native callback results')
        return
    decision=last['voterDecision']
    if not decision or decision['requiredMembers']!=list(VOTERS) or set(decision['memberResults'])!=set(VOTERS):
        raise ValueError('Refusal lost original three-voter decision')
    common=RequiredNativeFanout.validate({k:decision[k] for k in FIELDS})
    if any(RequiredNativeFanout.validate(v)!=common for v in decision['memberResults'].values()):raise ValueError('Voting decision changed')
    followers=last['followerResults']
    if lease:
        terminal=context['trace'][-5:]
        if (last['result']!='AGREES' or common['simulationInvoked'] or common['reason']!='SOURCE_OR_LEASE_INVALID'
                or common['simulationCallbacks']!=baseline or set(followers)!=set(FOLLOWERS)
                or any(RequiredNativeFanout.validate(v)!=common for v in followers.values())
                or [e['member'] for e in terminal]!=list(VOTERS+FOLLOWERS)
                or any(RequiredNativeFanout.validate(e['result'])!=common for e in terminal)
                or fault['elapsedMs']<fault['leaseMs']):raise ValueError('Expired lease lacks five independent denials')
        return
    if (last['result']!='REFUSED' or not common['simulationInvoked'] or common['simulationCallbacks']!=baseline+3
            or not fault['authorityFenceHeld'] or not fault['afterCandidateReadback'] or fault['protectionReadsAtFault']!=2
            or fault['beforeCommandConstruction'] is not False):raise ValueError('Held follower fault lost fresh voting agreement')
    if case==CASES[0]:
        terminal=context['trace'][-4:]
        if (followers or fault['exitCode']==0 or [e['member'] for e in terminal]!=list(VOTERS)+['rust']
                or 'errorType' not in terminal[-1]):raise ValueError('Actual required follower termination missing')
    else:
        if (set(followers)!=set(FOLLOWERS) or RequiredNativeFanout.validate(followers['rust'])!=common
                or followers['go']['simulationInvoked'] or followers['go']['simulationCallbacks']!=baseline+2
                or followers['go']['reason']!='SOURCE_OR_LEASE_INVALID' or fault['signedObservation'] is not False
                or fault['nativeResult']['reason']!='CURRENT_FRAME_NOT_ELIGIBLE'
                or fault['nativeResult']['simulationCallbacks']!=baseline+2 or not fault['nativeResult']['ingested']):
            raise ValueError('Actual non-voting follower divergence missing')
        RequiredNativeFanout.validate(followers['go'])

def inspect_refusal(request):
    owner=request['owner'];proof=owner['continuation'];validate_native_refusal(proof)
    authority=WriterAuthority(Path(request['authorityDirectory']),request['authorityId']);case=proof['case']
    active=authority.is_active(owner['enrollmentId'],owner['scope'])
    if active is not (case==CASES[3]) or revision(owner['scope'],owner['enrollmentId'],authority.authority_id)!=owner['writerRevision']:
        raise ValueError('Reopened continuation authority differs from refusal')
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
    ledger=CommandIntentStore(Path(owner['ledgerDirectory']),owner['writerRevision'])
    assert_pending_prefix(plant,ledger,request['beforeJournal'],proof['record'])
    if ledger.inspect()!=owner['intent'] or journal_sha(plant.export())!=proof['beforeJournalSHA256']:
        raise ValueError('Fresh refusal inspector lost exact state/intent')
    return {'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'case':case,'ownerActive':active,
        'committedEventCount':1,'journalSHA256':journal_sha(plant.export()),'intent':ledger.inspect(),
        'pendingCommandRetried':False,'acknowledgementWritten':False,'reconciliationExecutedStep':False,
        'nativeLeaseRestored':False,'capabilityMinted':False}

def run_refusals(report,run,work,commands,args,*,selected_cases=CASES,namespace="continuation"):
    if (type(selected_cases) is not tuple or not selected_cases or len(set(selected_cases))!=len(selected_cases)
            or any(case not in CASES for case in selected_cases)):
        raise ValueError("Explicit unique native refusal cases required")
    for case in selected_cases:refusal_epoch(case,namespace)
    from restarted_owner_qualification import spawn_owner
    from restarted_continuation import accounting
    run,work=Path(run),Path(work);work.mkdir(mode=0o700);durable=build_request(report,run)
    original=DurableStorageStore(Path(durable['plantDirectory']),durable['runId']);before=original.export()
    authority=WriterAuthority(Path(durable['authorityDirectory']),json.loads((run/'bootstrap.json').read_text())['authorityId'])
    common={k:durable[k] for k in ('runId','bootstrapPath','bootstrapSHA256','authorityDirectory')}
    common.update({'commands':commands,'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),'localaiRoot':str(args.localai_root),
        'pkiDirectory':str(run/'pki'),'die':False,'continuationStage':'refusal'})
    pki=module('refusal_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('refusal_tls',args.localai_root/'services/api/core/lane_tls.py');cases={}
    with environment({'RE_PKI_DIR':str(run/'pki')}):
        pki.issue('refusal-collector','client',[],[],None);pki.issue('refusal-sensor','server',[],['127.0.0.1'],None)
        for case in selected_cases:
            directory=work/case;directory.mkdir(mode=0o700);fork=clone_committed_plant(original,directory/'plant')
            request={**common,'directory':str(directory/'owner'),'plantDirectory':str(fork.path.parent),'refusalCase':case,
                'epoch':refusal_epoch(case,namespace),'journalSHA256':journal_sha(before),'stateSHA256':fork.state_token()['expectedStateSHA256']}
            owner=spawn_owner(request);proof=owner['continuation'];validate_native_refusal(proof)
            inspection={'owner':owner,'authorityDirectory':common['authorityDirectory'],'authorityId':authority.authority_id,
                'plantDirectory':str(fork.path.parent),'runId':fork.run_id,'beforeJournal':before}
            child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(inspection),capture_output=True,text=True,timeout=30)
            if child.returncode:raise ValueError('Fresh continuation refusal inspector failed: '+child.stderr[-1500:])
            inspected=json.loads(child.stdout)
            if inspected['pid'] in (os.getpid(),owner['pid']) or inspected['parentPid']!=os.getpid():raise ValueError('Fresh refusal inspector identity missing')
            allocated=accounting(fork.export(),pki,tls,steps=1,collector_name='refusal-collector')
            if original.export()!=before or fork.export()!=before:raise ValueError('Refusal inspection/accounting changed plant')
            authority.revoke(owner['enrollmentId']) # explicit retirement, especially for the lease-only case
            cases[case]={'result':'PASS','ownerPid':owner['pid'],'refusal':proof,'reconciliation':inspected,
                'accounting':allocated,'originalPlantUnchanged':True,'ownerRetiredAfterInspection':True,'followersVote':False}
            (directory/'inspection-request.json').write_text(json.dumps(inspection,indent=2)+'\n')
            (directory/'result.json').write_text(json.dumps(cases[case],indent=2)+'\n')
    for entry in (durable['old'],durable['new']):
        if CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']:
            raise ValueError('Refusal matrix changed original intent records')
    result={'result':'PASS','kind':'TEST_ONLY_NATIVE_CONTINUATION_REFUSALS','cases':cases,
        'fixtureNamespace':namespace,'selectedCases':list(selected_cases),'completeMatrix':selected_cases==CASES,
        'originalPlantUnchanged':True,'originalIntentsPreserved':True,'followersVote':False,'domainAdmission':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit continuation refusal inspection mode required')
    raw=sys.stdin.buffer.read(262145)
    if len(raw)>262144:raise ValueError('Continuation refusal inspection request exceeds bound')
    print(json.dumps(inspect_refusal(json.loads(raw))))
