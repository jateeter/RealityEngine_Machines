"""Explicit TEST_ONLY new-scope recovery on each unchanged refusal fork."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from command_intent_store import CommandIntentStore
from continuation_refusals import CASES,assert_pending_prefix,validate_native_refusal
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from process_reconciliation import build_request,journal_sha,revision
from run_sunspec_peer_probe import module,environment
from scoped_simulation_command import ScopedSimulationCommand
from writer_authority import WriterAuthority

RECOVERY_ID='scoped-restart-refusal-recovery-charge'

def assert_quarantined_origin(plant,ledger,record,state_sha,old_active):
    before=plant.export()
    assert_pending_prefix(plant,ledger,before,record)
    if (old_active is not False or record['command']['id']!='scoped-restart-continuation-charge'
            or record['command']['storagePowerKw']!='-1' or record['command']['expectedStateSHA256']!=state_sha
            or plant.state_token()['expectedStateSHA256']!=state_sha):
        raise ValueError('Recovery requires a retired owner and exact unchanged refused command state')

def validate_origin(request,plant,snapshot,grant):
    origin=request['recoveryOrigin'];proof=origin['continuation'];validate_native_refusal(proof)
    if proof['case'] not in CASES or proof['result']!='REFUSED':raise ValueError('Explicit validated refusal origin required')
    authority=WriterAuthority(Path(request['authorityDirectory']),grant.authority.authority_id)
    old=CommandIntentStore(Path(origin['ledgerDirectory']),origin['writerRevision'])
    assert_quarantined_origin(plant,old,proof['record'],snapshot.body['stateSHA256'],authority.is_active(origin['enrollmentId'],origin['scope']))
    if (old.inspect()!=origin['intent'] or journal_sha(plant.export())!=proof['beforeJournalSHA256']
            or request['journalSHA256']!=proof['beforeJournalSHA256']
            or revision(origin['scope'],origin['enrollmentId'],authority.authority_id)!=origin['writerRevision']
            or grant.revision()==origin['writerRevision'] or grant.enrollment_id==origin['enrollmentId']
            or grant.inbox_id==origin['scope']['inboxId'] or grant.epoch==origin['scope']['epoch']):
        raise ValueError('Recovery origin changed or old owner scope reused')
    return origin

def finish_recovery(plan,core,grant,request):
    origin=plan['recoveryOrigin'];adapter=plan['adapter'];plant=adapter.store;ledger=plan['ledger']
    if plan['profile'].command()['id']!=RECOVERY_ID:raise ValueError('Distinct recovery command identity required')
    gate=ScopedSimulationCommand(core,grant,plan['profile'].state_sha256,intent_store=ledger,
        persistent_adapter=adapter,command_profile=plan['profile'])
    result=gate.execute(gate.capability())
    try:gate.execute(gate.capability())
    except ValueError as error:
        if str(error)!='Command capability already consumed':raise
    else:raise ValueError('Recovery gateway replay accepted')
    old=CommandIntentStore(Path(origin['ledgerDirectory']),origin['writerRevision']);before_old=old.inspect();old_record=old.command()
    for attempted in (old_record,ledger.command()):
        try:old.reserve(attempted)
        except ValueError as error:
            if str(error)!='Command slot consumed; reconcile before any new scope':raise
        else:raise ValueError('Recovery reused old pending slot')
    try:CommandIntentStore(Path(origin['ledgerDirectory']),grant.revision())
    except ValueError as error:
        if str(error)!='Command intent owner scope mismatch':raise
    else:raise ValueError('Recovery rebound old ledger to new scope')
    after=plant.export()
    authority=WriterAuthority(Path(request['authorityDirectory']),grant.authority.authority_id)
    if (old.inspect()!=origin['intent'] or old.inspect()!=before_old or old_record!=origin['continuation']['record']
            or authority.is_active(origin['enrollmentId'],origin['scope']) or not grant.durable_active()
            or len(after['events'])!=2 or after['events'][:-1]!=plan['before']['events']
            or after['events'][-1]['previousSHA256']!=plan['before']['headSHA256']
            or after['events'][-1]['payload']!=plan['profile'].command()
            or ledger.inspect()['state']!='ACKNOWLEDGED' or plan['sequence'][0]!=2 or gate.adapter_calls!=1
            or len(adapter.protection_results)!=2 or any(not e['allowSimulatedDispatch'] for e in adapter.protection_results)
            or [e['event'] for e in adapter.transaction_audit]!=['BEGIN','CANDIDATE_UPDATED','COMMITTED']):
        raise ValueError('New recovery lost committed readback or old pending quarantine')
    return {'result':'PASS','originCase':origin['continuation']['case'],'samePlantBinding':plant_binding(plant),
        'oldCommandId':old_record['command']['id'],'newCommandId':RECOVERY_ID,'oldIntent':old.inspect(),'newIntent':ledger.inspect(),
        'oldWriterRevision':origin['writerRevision'],'newWriterRevision':grant.revision(),
        'oldOwnerActive':False,'newOwnerActiveAtCommit':True,'oldPendingResubmitted':False,'oldSlotReuse':'REFUSED',
        'oldLedgerRebinding':'REFUSED','gatewayReplay':'REFUSED','adapterCalls':1,'sensorReads':2,
        'protectionResults':adapter.protection_results,'protectionTransports':plan['transports'],
        'transactionAudit':adapter.transaction_audit,'commandResult':result,'beforeJournalSHA256':journal_sha(plan['before']),
        'afterJournalSHA256':journal_sha(after),'capabilityMinted':True,'commandDispatched':True,'followersVote':False}

def inspect_recovery(request):
    from restarted_continuation import inspect_continuation
    authority=WriterAuthority(Path(request['authorityDirectory']),request['authorityId'])
    for label in ('old','new'):
        entry=request[label]
        if (authority.is_active(entry['enrollmentId'],entry['scope'])
                or revision(entry['scope'],entry['enrollmentId'],authority.authority_id)!=entry['writerRevision']):
            raise ValueError('Recovery inspection requires both exact retired owner scopes')
    if request['old']['writerRevision']==request['new']['writerRevision']:raise ValueError('Old recovery writer reused')
    new=CommandIntentStore(Path(request['new']['ledgerDirectory']),request['new']['writerRevision'])
    if new.command()['command']['id']!=RECOVERY_ID:raise ValueError('New ACK is not the distinct recovery command')
    result=inspect_continuation(request)
    result.update({'kind':'TEST_ONLY_FRESH_PROCESS_REFUSAL_RECOVERY_RECONCILIATION','ownerScopesRetired':True,
        'oldPendingResubmitted':False,'newCommandId':RECOVERY_ID})
    return result

def run_recoveries(report,run,refusal_work,work,commands,args):
    from restarted_owner_qualification import spawn_owner
    from restarted_continuation import accounting
    run,refusal_work,work=Path(run),Path(refusal_work),Path(work);work.mkdir(mode=0o700)
    durable=build_request(report,run)
    primary=DurableStorageStore(Path(durable['plantDirectory']),durable['runId']);primary_before=primary.export()
    boot=run/'bootstrap.json';authority=WriterAuthority(run/'authority',json.loads(boot.read_text())['authorityId'])
    pki=module('refusal_recovery_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('refusal_recovery_tls',args.localai_root/'services/api/core/lane_tls.py')
    cases={}
    with environment({'RE_PKI_DIR':str(run/'pki')}):
        pki.issue('refusal-recovery-collector','client',[],[],None);pki.issue('refusal-recovery-sensor','server',[],['127.0.0.1'],None)
        for case in CASES:
            prior=report['continuationRefusals']['cases'][case]
            if prior['result']!='PASS' or not prior['ownerRetiredAfterInspection']:raise ValueError('Completed refusal and explicit retirement required')
            origin=json.loads((refusal_work/case/'owner/result.json').read_text())
            if origin['continuation']!=prior['refusal'] or origin['continuation']['case']!=case:
                raise ValueError('Refusal file differs from native report or requested origin case')
            plant=DurableStorageStore(refusal_work/case/'plant',origin['snapshot']['runId']);before=plant.export()
            request={'directory':str(work/case),'plantDirectory':str(plant.path.parent),'runId':plant.run_id,
                'journalSHA256':journal_sha(before),'stateSHA256':plant.state_token()['expectedStateSHA256'],
                'bootstrapPath':str(boot),'bootstrapSHA256':hashlib.sha256(boot.read_bytes()).hexdigest(),
                'authorityDirectory':str(run/'authority'),'pkiDirectory':str(run/'pki'),'commands':commands,
                'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),'localaiRoot':str(args.localai_root),
                'epoch':'refusal.recovery.'+case,'die':False,'continuationStage':'refusal-recovery','recoveryOrigin':origin}
            fresh=spawn_owner(request);proof=fresh['continuation'];after=plant.export()
            if (proof['result']!='PASS' or fresh['pid']==origin['pid'] or proof['oldWriterRevision']==proof['newWriterRevision']
                    or set(fresh['workerPids'].values())&set(origin['workerPids'].values())
                    or len(fresh['audit'])!=5 or any(e['result']!='AGREES' or e['followersVote'] is not False for e in fresh['audit'])
                    or after['events'][:-1]!=before['events'] or proof['samePlantBinding']!=plant_binding(plant)):
                raise ValueError('Recovery lacks fresh same-plant five-member qualification')
            authority.revoke(fresh['enrollmentId'])
            inspection={'plantDirectory':str(plant.path.parent),'runId':plant.run_id,'journalSHA256':journal_sha(after),
                'authorityDirectory':str(run/'authority'),'authorityId':authority.authority_id,
                'old':{k:origin[k] for k in ('ledgerDirectory','writerRevision','intent','enrollmentId','scope')},
                'new':{k:fresh[k] for k in ('ledgerDirectory','writerRevision','intent','enrollmentId','scope')}}
            child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(inspection),capture_output=True,text=True,timeout=30)
            if child.returncode:raise ValueError('Fresh recovery inspector refused: '+child.stderr[-1500:])
            inspected=json.loads(child.stdout)
            if inspected['pid'] in (os.getpid(),fresh['pid'],origin['pid']) or inspected['parentPid']!=os.getpid():raise ValueError('Fresh recovery inspector identity missing')
            allocated=accounting(after,pki,tls,collector_name='refusal-recovery-collector')
            if plant.export()!=after:raise ValueError('Recovery inspection/accounting changed committed plant')
            cases[case]={'result':'PASS','recovery':proof,'freshProcessReconciliation':inspected,'accounting':allocated,
                'oldOwnerPid':origin['pid'],'newOwnerPid':fresh['pid'],'sameRefusedPlant':True,'followersVote':False}
            (work/case/'recovery-report.json').write_text(json.dumps(cases[case],indent=2)+'\n')
    if primary.export()!=primary_before:raise ValueError('Refusal recoveries changed the separate original plant')
    for entry in (durable['old'],durable['new']):
        if CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']:
            raise ValueError('Refusal recoveries changed original reconciled intent records')
    result={'result':'PASS','kind':'TEST_ONLY_FOUR_REFUSAL_FORK_RECOVERIES','cases':cases,
        'originalPlantUnchanged':True,'originalIntentsPreserved':True,
        'oldPendingIntentsPreserved':True,'automaticFailoverQualified':False,'domainAdmission':False,'followersVote':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit refusal recovery inspection mode required')
    raw=sys.stdin.buffer.read(262145)
    if len(raw)>262144:raise ValueError('Recovery inspection request exceeds bound')
    print(json.dumps(inspect_recovery(json.loads(raw))))
