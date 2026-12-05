"""Owned native-authorized sim.1 continuation crashes; no PENDING retry or ACK repair."""
from contextlib import closing
import hashlib,json,os,sqlite3,stat,subprocess,sys
from pathlib import Path
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore,encode,private_path
from fenced_storage_adapter import plant_binding
from process_crash_boundaries import checkpoint
from process_reconciliation import build_request,journal_sha,revision
from run_sunspec_peer_probe import module,environment
from writer_authority import WriterAuthority,_EXECUTION_FENCES

EXITS={'before-commit':81,'after-commit-before-ack':82}

def execute_crashing_command(plan,gate,core,grant,request,context):
    mode=request['crashMode'];adapter=plan['adapter'];ledger=plan['ledger'];checks=[0]
    if mode not in EXITS or not context:raise ValueError('Explicit qualified native crash context required')
    original=adapter.execute
    def terminate(receipt=None):
        authority=WriterAuthority(Path(request['authorityDirectory']),grant.authority.authority_id)
        held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
        pending=ledger.inspect()
        if (checks[0]!=2 or len(core.audit)!=5 or plan['sequence'][0]!=2
                or pending['state']!='PENDING' or not grant.durable_active() or core._revoked
                or bool(held is not None and held.in_transaction)!=(mode=='before-commit')):
            raise ValueError('Native crash missed protected authorization/transaction boundary')
        body={'kind':'TEST_ONLY_NATIVE_CONTINUATION_CRASH_CHECKPOINT','mode':mode,'pid':os.getpid(),
            'authorityId':authority.authority_id,'scope':grant.scope(),'enrollmentId':grant.enrollment_id,
            'writerRevision':grant.revision(),'ledgerDirectory':str(ledger.path.parent),'intent':pending,
            'record':gate._intent_record(),'adapterCalls':gate.adapter_calls,'authorizationChecks':checks[0],
            'sensorReads':plan['sequence'][0],'protectionResults':adapter.protection_results,
            'protectionTransports':plan['transports'],'transactionAudit':adapter.transaction_audit,
            'authorityFenceHeld':mode=='before-commit','nativeAudit':core.audit,'nativeContext':context,
            'beforeJournalSHA256':journal_sha(plan['before']),
            'receiptSHA256':None if receipt is None else hashlib.sha256(encode(receipt).encode()).hexdigest()}
        checkpoint(request['checkpointPath'],body)
        # Auxiliary projection is not an owner-connection worker. Native handles,
        # TLS sockets and open SQLite transactions receive no Python cleanup.
        plan['beforeExit']();os._exit(EXITS[mode])
    def crash_execute(command,authorize):
        def checked():
            valid=authorize();checks[0]+=1
            if valid is not True:raise ValueError('Native authorization refused before crash')
            if mode=='before-commit' and checks[0]==2:terminate()
            return valid
        response=original(command,checked)
        if mode=='after-commit-before-ack':terminate(response['receipt'])
        raise ValueError('Native continuation crash checkpoint not reached')
    adapter.execute=crash_execute
    gate.execute(gate.capability())
    raise ValueError('Crash command unexpectedly returned')

def clone_committed_plant(plant,directory):
    """SQLite read snapshot into a new private test fork, never the original store."""
    before=plant.export()
    if len(before['events'])!=1:raise ValueError('Exactly one committed source event required for crash fork')
    target=private_path(directory,create=True)
    fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with closing(sqlite3.connect(plant.path.as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(target)) as destination:
        source.backup(destination)
    fork=DurableStorageStore(Path(directory),plant.run_id)
    if fork.export()!=before or plant.export()!=before or plant_binding(fork)==plant_binding(plant):
        raise ValueError('Crash fork lost the committed source snapshot or separate binding')
    return fork

def load_checkpoint(path,expected_sha):
    path=Path(path);AuthorityBootstrap._directory(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno());raw=stream.read(262145)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)!=0o600
            or info.st_nlink!=1 or len(raw)>262144 or hashlib.sha256(raw).hexdigest()!=expected_sha):
        raise ValueError('Native checkpoint file/pin differs')
    return json.loads(raw)

def validate_checkpoint(saved,mode):
    context=saved['nativeContext'];audit=saved['nativeAudit'];trace=context['trace']
    expected=['BEGIN','CANDIDATE_UPDATED']+(['COMMITTED'] if mode=='after-commit-before-ack' else [])
    if (mode not in EXITS or saved['mode']!=mode or saved['kind']!='TEST_ONLY_NATIVE_CONTINUATION_CRASH_CHECKPOINT'
            or saved['authorityFenceHeld'] is not (mode=='before-commit') or saved['adapterCalls']!=1
            or saved['authorizationChecks']!=2 or saved['sensorReads']!=2 or saved['intent']['state']!='PENDING'
            or len(saved['protectionResults'])!=2 or len(saved['protectionTransports'])!=2
            or any(not x['allowSimulatedDispatch'] for x in saved['protectionResults'])
            or [x['event'] for x in saved['transactionAudit']]!=expected
            or saved['transactionAudit'][1]['transactionReadbackMatched'] is not True
            or context['cold']['simulationInvoked'] or context['cold']['simulationCallbacks']!=0
            or context['qualification']['signatureVerified'] is not True
            or not context['qualification']['nativeResult']['simulationInvoked']
            or context['qualification']['grantRevision']!=saved['writerRevision'] or len(audit)!=5 or len(trace)!=25
            or any(e['result']!='AGREES' or e['followersVote'] is not False
                or e['voters']!=['cpp','lsp','scala'] or e['followers']!=['rust','go'] for e in audit)
            or [e['member'] for e in trace[-5:]]!=['cpp','lsp','scala','rust','go']
            or any(e['method']!='attempt_simulation' or not e['result']['simulationInvoked'] for e in trace[-5:])):
        raise ValueError('Native checkpoint lacks actual full protected five-runtime coverage')

def classify_journal(before,after,mode,record,candidate_sha,receipt_sha=None):
    if mode not in EXITS or len(before['events'])!=1:raise ValueError('Explicit one-step native crash origin required')
    if mode=='before-commit':
        if after!=before or journal_sha(after)==candidate_sha:raise ValueError('Uncommitted native crash changed plant')
        return 'NO_NEW_COMMITTED_PLANT_EFFECT'
    events=after['events'];header=lambda j:{k:v for k,v in j.items() if k not in ('events','headSHA256')}
    if (len(events)!=2 or events[:-1]!=before['events'] or header(before)!=header(after)
            or events[-1]['previousSHA256']!=before['headSHA256'] or events[-1]['operation']!='STEP'
            or events[-1]['payload']!=record['command'] or events[-1]['receipt']['applied'] is not True
            or events[-1]['receipt']['replayed'] is not False or events[-1]['receipt']['stateBinding']['matched'] is not True
            or journal_sha(after)!=candidate_sha
            or hashlib.sha256(encode(events[-1]['receipt']).encode()).hexdigest()!=receipt_sha):
        raise ValueError('Committed native crash differs from exact candidate and receipt')
    return 'NEW_COMMIT_UNACKNOWLEDGED_QUARANTINED'

def inspect_native_crash(request):
    saved=load_checkpoint(request['checkpointPath'],request['checkpointSHA256']);mode=request['crashMode']
    validate_checkpoint(saved,mode)
    authority=WriterAuthority(Path(request['authorityDirectory']),saved['authorityId'])
    if authority.is_active(saved['enrollmentId'],saved['scope']):raise ValueError('Dead native owner not quarantined')
    if revision(saved['scope'],saved['enrollmentId'],saved['authorityId'])!=saved['writerRevision']:
        raise ValueError('Native writer/enrollment revision differs')
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);after=plant.export()
    ledger=CommandIntentStore(Path(saved['ledgerDirectory']),saved['writerRevision']);intent=ledger.inspect()
    if (intent!=saved['intent'] or intent['state']!='PENDING' or ledger.command()!=saved['record']
            or saved['record']['plantBindingSHA256']!=plant_binding(plant)
            or journal_sha(request['beforeJournal'])!=saved['beforeJournalSHA256']):
        raise ValueError('Native crash lost pending command/plant binding')
    classification=classify_journal(request['beforeJournal'],after,mode,saved['record'],
        saved['transactionAudit'][1]['candidateSHA256'],saved['receiptSHA256'])
    return {'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'classification':classification,
        'journalSHA256':journal_sha(after),'committedEventCount':len(after['events']),'intent':intent,
        'ownerActive':False,'pendingCommandRetried':False,'reconciliationExecutedStep':False,
        'acknowledgementWritten':False,'nativeLeaseRestored':False,'capabilityMinted':False}

def run_native_crashes(report,run,work,commands,args):
    from restarted_owner_qualification import wait_workers_dead
    from restarted_continuation import accounting
    run,work=Path(run),Path(work);work.mkdir(mode=0o700);durable=build_request(report,run)
    original=DurableStorageStore(Path(durable['plantDirectory']),durable['runId']);before=original.export()
    authority=WriterAuthority(Path(durable['authorityDirectory']),json.loads((run/'bootstrap.json').read_text())['authorityId'])
    common={k:durable[k] for k in ('runId','bootstrapPath','bootstrapSHA256','authorityDirectory')}
    common.update({'commands':commands,'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),
        'localaiRoot':str(args.localai_root),'pkiDirectory':str(run/'pki'),'die':False,'continuationStage':'crash'})
    pki=module('native_crash_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('native_crash_tls',args.localai_root/'services/api/core/lane_tls.py')
    cases={}
    with environment({'RE_PKI_DIR':str(run/'pki')}):
        pki.issue('native-crash-collector','client',[],[],None);pki.issue('native-crash-sensor','server',[],['127.0.0.1'],None)
        for mode,expected_exit in EXITS.items():
            case=work/mode;case.mkdir(mode=0o700);fork=clone_committed_plant(original,case/'plant')
            request={**common,'directory':str(case/'owner'),'plantDirectory':str(fork.path.parent),'crashMode':mode,
                'epoch':'native.continuation.crash.'+mode,'journalSHA256':journal_sha(before),
                'stateSHA256':fork.state_token()['expectedStateSHA256'],'checkpointPath':str(case/'checkpoint.json')}
            with (case/'owner.log').open('w') as log:
                child=subprocess.run([sys.executable,str(Path(__file__).with_name('restarted_owner_qualification.py')),'--owner'],
                    input=json.dumps(request),stdout=log,stderr=subprocess.STDOUT,text=True,timeout=240)
            if child.returncode!=expected_exit:raise ValueError('Native continuation missed crash checkpoint; inspect '+str(case/'owner.log'))
            request.update({'checkpointSHA256':hashlib.sha256((case/'checkpoint.json').read_bytes()).hexdigest(),'beforeJournal':before})
            saved=load_checkpoint(request['checkpointPath'],request['checkpointSHA256']);validate_checkpoint(saved,mode)
            wait_workers_dead(saved['nativeContext']['workerPids'])
            active=authority.is_active(saved['enrollmentId'],saved['scope'])
            if not active:raise ValueError('Native crash confounded with preexisting owner revocation')
            authority.revoke(saved['enrollmentId'])
            inspected=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(request),
                capture_output=True,text=True,timeout=30)
            if inspected.returncode:raise ValueError('Fresh native crash inspector refused: '+inspected.stderr[-1500:])
            result=json.loads(inspected.stdout)
            if result['pid'] in (os.getpid(),saved['pid']) or result['parentPid']!=os.getpid():raise ValueError('Independent crash inspector missing')
            journal=fork.export();allocated=accounting(journal,pki,tls,steps=len(journal['events']),collector_name='native-crash-collector')
            if fork.export()!=journal or original.export()!=before:raise ValueError('Crash reconciliation/accounting changed plant')
            cases[mode]={'result':'PASS','writerExitCode':child.returncode,'checkpoint':saved,'reconciliation':result,
                'accounting':allocated,'ownerActiveAfterDeathBeforeQuarantine':active,'explicitDeadOwnerQuarantine':True,
                'nativeWorkersTerminated':True,'independentTestFork':True,'originalPlantUnchanged':True,'followersVote':False}
            (case/'request.json').write_text(json.dumps(request,indent=2)+'\n')
            (case/'result.json').write_text(json.dumps(cases[mode],indent=2)+'\n')
    for entry in (durable['old'],durable['new']):
        if CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']:
            raise ValueError('Native crash tests changed original reconciled intent')
    result={'result':'PASS','kind':'TEST_ONLY_NATIVE_AUTHORIZED_CONTINUATION_CRASHES','cases':cases,
        'originalPlantUnchanged':True,'originalIntentsPreserved':True,'followersVote':False,
        'automaticFailoverQualified':False,'domainAdmission':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit native crash inspection mode required')
    raw=sys.stdin.buffer.read(262145)
    if len(raw)>262144:raise ValueError('Native crash inspection request exceeds bound')
    print(json.dumps(inspect_native_crash(json.loads(raw))))
