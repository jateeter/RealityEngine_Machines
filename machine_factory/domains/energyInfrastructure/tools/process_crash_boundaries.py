"""Owned abrupt-exit component fixtures; no native quorum or restored capability."""
import hashlib,json,os,subprocess,sys,time,uuid
from pathlib import Path
from authenticated_observation_ingress import source_pins
from command_intent_store import CommandIntentStore
from durable_storage import ROOT,DurableStorageStore,encode
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from observation_inbox import digest
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from prepared_storage_adapter import source_snapshot
from scoped_simulation_command import prepare_initialized_ramp
from writer_authority import WriterAuthority,_EXECUTION_FENCES
MODES=('before-commit','after-commit-before-ack')

def checkpoint(path,body):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as stream:json.dump(body,stream,sort_keys=True);stream.flush();os.fsync(stream.fileno())

def crash_writer(request):
    mode=request['mode']
    if mode not in MODES:raise ValueError('Explicit component crash mode required')
    authority=WriterAuthority(Path(request['authorityDirectory']),request['authorityId'])
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
    ledger=CommandIntentStore(Path(request['ledgerDirectory']),request['scopeSHA256'])
    if ledger.inspect()['state']!='PENDING' or ledger.command()!=request['record']:raise ValueError('Reserved fixture intent required')
    state=request['record']['command']['expectedStateSHA256'];binding=plant_binding(plant)
    relay=DurableProtection(Path(request['relayDirectory']),binding)
    clock=lambda:int(time.time()*1000)
    def sample():return {'observedAtMs':clock(),'stateSHA256':state,'quality':'GOOD','voltageV':'230','frequencyHz':'60','storedEnergyKWh':'3.6','storagePowerKw':'-4','pccImportKw':'6','controllerAvailable':True,'communicationsAvailable':True}
    adapter=PreparedProtectedStorageAdapter(plant,relay,sample,clock,lambda:authority.execution_fence(request['enrollmentId'],request['scope']))
    adapter.prepare(request['record']['command']);checks=[0]
    def authorize():
        checks[0]+=1
        if not authority.is_active(request['enrollmentId'],request['scope']):raise ValueError('Fixture owner invalid before crash checkpoint')
        if mode=='before-commit' and checks[0]==2:
            held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
            if held is None or not held.in_transaction:raise ValueError('Actual held authority transaction required')
            checkpoint(request['checkpointPath'],{'stage':'BEFORE_COMMIT','pid':os.getpid(),'authorityFenceHeld':True,'authorizationChecks':checks[0],
                'transactionAudit':adapter.transaction_audit,'protectionReadCount':len(adapter.protection_results),'intent':ledger.inspect()})
            os._exit(77)
        return True
    result=adapter.execute(request['record']['command'],authorize)
    if mode=='after-commit-before-ack':
        held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
        if held is not None or checks[0]!=2:raise ValueError('Completed protected transaction required before ACK-loss checkpoint')
        checkpoint(request['checkpointPath'],{'stage':'AFTER_COMMIT_BEFORE_ACK','pid':os.getpid(),'authorityFenceHeld':False,
            'authorizationChecks':checks[0],'transactionAudit':adapter.transaction_audit,'protectionReadCount':len(adapter.protection_results),
            'intent':ledger.inspect(),'receiptSHA256':hashlib.sha256(encode(result['receipt']).encode()).hexdigest()})
        os._exit(78)
    raise ValueError('Declared abrupt-exit checkpoint not reached')

def inspect_crash(request):
    authority=WriterAuthority(Path(request['authorityDirectory']),request['authorityId'])
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
    ledger=CommandIntentStore(Path(request['ledgerDirectory']),request['scopeSHA256']);journal=plant.export()
    if (authority.is_active(request['enrollmentId'],request['scope']) or ledger.inspect()!=request['intent']
            or ledger.inspect()['state']!='PENDING' or ledger.command()!=request['record']
            or request['mode'] not in MODES):
        raise ValueError('Crash reconciliation lost durable owner/intent quarantine')
    if request['mode']=='before-commit':
        if journal_sha(journal)!=request['beforeJournalSHA256'] or journal['events']:raise ValueError('Uncommitted crash changed plant')
        classification='NO_COMMITTED_PLANT_EFFECT'
    else:
        events=journal['events'];saved=json.loads(Path(request['checkpointPath']).read_text())
        if (len(events)!=1 or events[0]['operation']!='STEP' or events[0]['payload']!=request['record']['command']
                or events[0]['receipt']['applied'] is not True or events[0]['receipt']['replayed'] is not False
                or journal_sha(journal)!=saved['transactionAudit'][1]['candidateSHA256']
                or journal_sha(journal)==request['beforeJournalSHA256']):
            raise ValueError('Committed-but-unacknowledged crash lacks exact committed journal evidence')
        classification='COMMITTED_UNACKNOWLEDGED_QUARANTINED'
    return {'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'classification':classification,
            'journalSHA256':journal_sha(journal),'committedEventCount':len(journal['events']),'intent':ledger.inspect(),
            'ownerActive':False,'reconciliationExecutedStep':False,'pendingCommandRetried':False,'acknowledgementWritten':False,'nativeLeaseRestored':False,'capabilityMinted':False}

def spawn_writer(request):
    return subprocess.run([sys.executable,str(Path(__file__).resolve()),'--crash-writer'],input=json.dumps(request),capture_output=True,text=True,timeout=45)


def run_case(work,mode):
    if mode not in MODES:raise ValueError('Unknown component crash case')
    work=Path(work);work.mkdir(mode=0o700)
    authority=WriterAuthority.create_test_only(work/'authority')
    scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':hashlib.sha256(mode.encode()).hexdigest(),'certificateSHA256':'a'*64,
        'epoch':'component.crash.'+mode,'sourcePins':dict(source_pins())}
    identity=authority.enroll_test_only(scope)
    profile=ROOT/'assets/storage-device-opening-profile.json'
    plant=DurableStorageStore.create(work/'plant','component.crash.'+mode,{'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',
        'profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
    before=plant.export();state=plant.state_token()['expectedStateSHA256']
    DurableProtection.create(work/'relay',plant_binding(plant))
    record={'plantBindingSHA256':plant_binding(plant),'command':{'id':'scoped-ramp-charge','storagePowerKw':'-1','expectedStateSHA256':state}}
    ledger=CommandIntentStore.create(work/'intent',digest(scope));ledger.reserve(record)
    request={'mode':mode,'authorityDirectory':str(authority.path.parent),'authorityId':authority.authority_id,
        'enrollmentId':identity,'scope':scope,'scopeSHA256':digest(scope),'plantDirectory':str(plant.path.parent),'runId':plant.run_id,
        'ledgerDirectory':str(ledger.path.parent),'relayDirectory':str(work/'relay'),'record':record,'intent':ledger.inspect(),
        'beforeJournalSHA256':journal_sha(before),'checkpointPath':str(work/'checkpoint.json')}
    try:completed=spawn_writer(request)
    finally:
        active_after_death=authority.is_active(identity,scope)
        authority.revoke(identity,'OWNER_REVOKED')
    (work/'writer.stdout.log').write_text(completed.stdout);(work/'writer.stderr.log').write_text(completed.stderr)
    expected_exit=77 if mode=='before-commit' else 78
    if completed.returncode!=expected_exit:raise ValueError('Owned crash writer missed abrupt-exit checkpoint: '+completed.stderr[-2000:])
    observed=json.loads((work/'checkpoint.json').read_text())
    expected_stage='BEFORE_COMMIT' if mode=='before-commit' else 'AFTER_COMMIT_BEFORE_ACK'
    expected_events=['BEGIN','CANDIDATE_UPDATED']+(['COMMITTED'] if mode=='after-commit-before-ack' else [])
    if (observed['pid']==os.getpid() or observed['stage']!=expected_stage or observed['authorizationChecks']!=2
            or observed['authorityFenceHeld'] is not (mode=='before-commit') or observed['protectionReadCount']!=2 or observed['intent']!=request['intent']
            or [e['event'] for e in observed['transactionAudit']]!=expected_events
            or observed['transactionAudit'][1]['transactionReadbackMatched'] is not True):
        raise ValueError('Actual protected uncommitted update checkpoint missing')
    if not active_after_death:raise ValueError('Process death was confounded with preexisting revocation')
    # An explicit trusted fixture owner quarantines the dead enrollment. A crash
    # is never treated as automatic durable policy revocation or permission.
    inspected=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect-crash'],input=json.dumps(request),capture_output=True,text=True,timeout=30)
    if inspected.returncode:raise ValueError('Fresh crash inspector refused: '+inspected.stderr[-2000:])
    result=json.loads(inspected.stdout)
    if result['pid'] in (os.getpid(),observed['pid']) or result['parentPid']!=os.getpid():raise ValueError('Fresh post-crash inspector required')
    (work/'request.json').write_text(json.dumps(request,indent=2)+'\n');(work/'inspector.json').write_text(json.dumps(result,indent=2)+'\n')
    receipt={'result':'PASS','mode':mode,'writerPid':observed['pid'],'writerExitCode':completed.returncode,
        'checkpoint':observed,'reconciliation':result,'ownerActiveAfterDeathBeforeQuarantine':active_after_death,
        'explicitDeadOwnerQuarantine':True,'componentFixtureOnly':True,'nativeAuthorizationPerformed':False,'fullRestartedOwnerQualified':False}
    (work/'result.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt

def run_crash_boundaries(work):
    work=Path(work).resolve()
    if work.is_relative_to(ROOT):raise ValueError('Private crash work must remain outside source package')
    pins=source_snapshot();work.mkdir(mode=0o700)
    result={'result':'PASS','cases':{mode:run_case(work/mode,mode) for mode in MODES},'nativeAuthorizationPerformed':False}
    if source_snapshot()!=pins:raise ValueError('Source changed during process crash probes')
    result['sourceManifestSHA256']=pins['asset-manifest.json']
    (work/'suite-result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1:3]==['--test-only','--work-dir']:
        print(json.dumps(run_crash_boundaries(Path(sys.argv[3]))));sys.exit(0)
    if sys.argv[1:] not in [['--crash-writer'],['--inspect-crash']]:raise ValueError('Explicit owned component-fixture mode required')
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536:raise ValueError('Bounded fixture request required')
    request=json.loads(raw)
    if sys.argv[1]=='--crash-writer':crash_writer(request)
    else:print(json.dumps(inspect_crash(request)))
