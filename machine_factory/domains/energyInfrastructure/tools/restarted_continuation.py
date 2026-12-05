"""Bounded TEST_ONLY continuation: fresh capability, signed relay and durable ACK."""
from fractions import Fraction as F
from contextlib import closing
from copy import deepcopy
import hashlib,json,os,sqlite3,stat,subprocess,sys,time
from pathlib import Path
from command_intent_store import CommandIntentStore
from authority_bootstrap import AuthorityBootstrap
from durable_storage import DurableStorageStore,encode
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from protection_tls_peer import pair as protection_pair
from run_bound_storage_provider import evaluate_received
from run_integrated_accounting import worker,provider_read
from run_sunspec_peer_probe import context,pin,module,environment
from scoped_simulation_command import ScopedSimulationCommand,prepare_committed_continuation
from signed_protection_source import SignedProtectionSource
from simulator_evidence import sign
from writer_authority import WriterAuthority

STAGES=('reserve','stale','commit','crash','refusal','refusal-recovery','protection-fault','ac01-dispatch')

def prepare_owner(request,plant,snapshot,grant,work,pki,tls,collector,*,before_exit=None):
    stage=request['continuationStage']
    if stage not in STAGES or request['die']!=(stage=='reserve'):raise ValueError('Explicit continuation stage required')
    if stage=='crash':
        from native_continuation_crashes import execute_crashing_command
        if request.get('crashMode') not in ('before-commit','after-commit-before-ack') or not callable(before_exit):
            raise ValueError('Explicit native continuation crash mode and auxiliary shutdown required')
    if stage=='refusal':
        from continuation_refusals import CASES,execute_refusal
        if request.get('refusalCase') not in CASES:raise ValueError('Explicit continuation refusal case required')
    if stage in ('refusal-recovery','protection-fault'):
        from continuation_refusal_recoveries import validate_origin,finish_recovery
        from scoped_simulation_command import prepare_refusal_recovery
        recovery_origin=validate_origin(request,plant,snapshot,grant)
    fault=None
    if stage=='protection-fault':
        from recovery_protection_faults import Fault,finish_fault
        from scoped_simulation_command import prepare_protection_recovery
        fault=Fault(request['protectionFault'])
    if stage=='ac01-dispatch':
        from ac01_dispatch import prepare_profile,finish
    sensor_name={'ac01-dispatch':'ac01-sensor','protection-fault':'protection-fault-sensor','crash':'native-crash-sensor','refusal':'refusal-sensor','refusal-recovery':'refusal-recovery-sensor'}.get(stage,'continuation-sensor')
    binding=plant_binding(plant);sensor=pki.paths(sensor_name);sp,cp=pin(sensor['cert']),pin(collector['cert'])
    server,client=context(tls,sensor,True),context(tls,collector)
    if stage=='ac01-dispatch':
        relay_directory=Path(request['ac01RelayDirectory'])
        if relay_directory.resolve()!=plant.path.parent.parent/'relay':raise ValueError('AC01 persistent relay path differs')
        relay=DurableProtection(relay_directory,binding)
        if relay.snapshot()['tripLatched']:raise ValueError('AC01 cannot dispatch after a trip')
    else:relay=DurableProtection.create(work/'relay',binding)
    source=SignedProtectionSource.create(work/'source',sp,binding,request['epoch'])
    sequence=[0];traces=[];clock=lambda:int(time.time()*1000)
    def producer():
        sequence[0]+=1;sample=snapshot.protection_sample(clock());snapshot.verify_protection(sample)
        statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE','plantBindingSHA256':binding,
            'epoch':request['epoch'],'sequence':sequence[0],'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],
            'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':10,'sample':sample}
        return fault.produce(statement,sensor['key']) if fault else sign(statement,sensor['key'])
    def supplier():
        received,served=protection_pair(server,client,sp,cp,producer)
        if not served['readServed'] or served['writeApplied']:raise ValueError('Continuation sensor wrote state')
        if fault:fault.verify_diagnostic(snapshot,received['evidence'])
        else:snapshot.verify_protection(received['evidence']['statement']['sample'])
        traces.append({'client':received['transport'],'server':served['transport']});return received['evidence']
    adapter=PreparedProtectedStorageAdapter(plant,relay,source.provider(supplier,Path(sensor['cert']).read_text(),clock),clock,
        lambda:grant.authority.execution_fence(grant.enrollment_id,grant.scope()))
    state,sha=snapshot.body['stateSHA256'],request['journalSHA256']
    if stage=='ac01-dispatch':profile=prepare_profile(adapter,state,sha,request)
    elif fault:profile=prepare_protection_recovery(adapter,state,sha,request['protectionFault'],recovery_origin['continuation']['case'])
    elif stage=='refusal-recovery':profile=prepare_refusal_recovery(adapter,state,sha)
    else:profile=prepare_committed_continuation(adapter,state,sha,pending=stage in ('reserve','stale'))
    adapter.prepare(profile.command())
    plan={'adapter':adapter,'profile':profile,'ledger':CommandIntentStore.create(work/'intent',grant.revision()),
        'sequence':sequence,'transports':traces,'before':plant.export(),'work':work,'beforeExit':before_exit}
    if stage=='ac01-dispatch':plan.update({'finishAC01':finish,'source':source})
    if fault:plan.update({'fault':fault,'source':source,'recoveryOrigin':recovery_origin,'finishFault':finish_fault})
    if stage=='crash':plan['executeCrash']=execute_crashing_command
    if stage=='refusal':plan['executeRefusal']=execute_refusal
    if stage=='refusal-recovery':plan.update({'recoveryOrigin':recovery_origin,'finishRecovery':finish_recovery})
    return plan

def read_capability(path):
    AuthorityBootstrap._directory(Path(path).parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno());raw=stream.read(4097)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1
            or stat.S_IMODE(info.st_mode)!=0o600 or len(raw)>4096):raise ValueError('Unsafe old capability handoff')
    return json.loads(raw)

def complete_owner(plan,core,grant,request,*,context=None):
    stage=request['continuationStage'];adapter=plan['adapter'];ledger=plan['ledger'];plant=adapter.store
    if stage=='ac01-dispatch':return plan['finishAC01'](plan,core,grant,request)
    if stage=='protection-fault':return plan['finishFault'](plan,core,grant,request,context)
    if stage=='refusal':return plan['executeRefusal'](plan,core,grant,request,context)
    if stage=='refusal-recovery':return plan['finishRecovery'](plan,core,grant,request)
    gate=ScopedSimulationCommand(core,grant,plan['profile'].state_sha256,intent_store=ledger,
        persistent_adapter=adapter,command_profile=plan['profile'])
    if stage=='crash':
        return plan['executeCrash'](plan,gate,core,grant,request,context)
    if stage=='reserve':
        ledger.reserve(gate._intent_record())
        path=plan['work']/'old.capability'
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'w') as stream:stream.write(encode(gate.capability()));stream.flush();os.fsync(stream.fileno())
        return {'stage':stage,'capabilityPath':str(path),'capabilityMinted':True,'commandDispatched':False}
    origin=request['continuationOrigin'];old=CommandIntentStore(Path(origin['ledgerDirectory']),origin['writerRevision'])
    authority=WriterAuthority(Path(request['authorityDirectory']),grant.authority.authority_id)
    if (authority.is_active(origin['enrollmentId'],origin['scope'])
            or old.inspect()!=origin['intent'] or old.inspect()['state']!='PENDING'):
        raise ValueError('Continuation origin not quarantined')
    if stage=='stale':
        old_capability=read_capability(origin['continuation']['capabilityPath']);own_capability=gate.capability()
        if (old_capability['assetId']!=own_capability['assetId'] or old_capability['command']!=own_capability['command']
                or old_capability['token']==own_capability['token']):
            raise ValueError('Stale capability probe must isolate the changed token')
        try:gate.execute(old_capability)
        except ValueError as error:
            if str(error)!='Command capability mismatch':raise
        else:raise ValueError('Dead owner capability accepted')
        try:gate.execute(gate.capability())
        except ValueError as error:
            if str(error)!='Command capability already consumed':raise
        else:raise ValueError('Rejected gateway reused')
        if (gate.adapter_calls or plan['sequence'][0] or ledger.inspect() is not None
                or plant.export()!=plan['before'] or not grant.durable_active() or core._revoked):
            raise ValueError('Stale capability refusal was confounded or changed state')
        return {'stage':stage,'oldCapability':'REFUSED','onlyTokenDiffers':True,'gatewayReuse':'REFUSED','intentReserved':False,
            'adapterCalls':0,'sensorReads':0,'plantUnchanged':True,'capabilityMinted':True,'commandDispatched':False}
    result=gate.execute(gate.capability())
    # Consumption must deny replay before any further adapter or relay work.
    try:gate.execute(gate.capability())
    except ValueError as error:
        if str(error)!='Command capability already consumed':raise
    else:raise ValueError('Continuation command replayed')
    after=plant.export();events=after['events']
    if (len(events)!=2 or events[:-1]!=plan['before']['events']
            or events[-1]['previousSHA256']!=plan['before']['headSHA256']
            or events[-1]['payload']!=plan['profile'].command() or ledger.inspect()['state']!='ACKNOWLEDGED'
            or old.inspect()!=origin['intent'] or plan['sequence'][0]!=2 or gate.adapter_calls!=1
            or len(adapter.protection_results)!=2 or any(not x['allowSimulatedDispatch'] for x in adapter.protection_results)
            or adapter.transaction_audit[-1]['event']!='COMMITTED'):
        raise ValueError('Continuation commit/ACK/protection prefix differs')
    return {'stage':stage,'result':'PASS','capabilityMinted':True,'commandDispatched':True,'command':plan['profile'].command(),
        'gatewayReplay':'REFUSED','adapterCalls':gate.adapter_calls,'sensorReads':plan['sequence'][0],
        'protectionResults':adapter.protection_results,'protectionTransports':plan['transports'],
        'transactionAudit':adapter.transaction_audit,'commandResult':result,'oldIntent':old.inspect(),
        'beforeJournalSHA256':journal_sha(plan['before']),'afterJournalSHA256':journal_sha(after)}

def inspect_continuation(request):
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);before=plant.export()
    old=CommandIntentStore(Path(request['old']['ledgerDirectory']),request['old']['writerRevision'])
    new=CommandIntentStore(Path(request['new']['ledgerDirectory']),request['new']['writerRevision'])
    record=new.command()
    acknowledged=new.inspect()
    with closing(sqlite3.connect(new.path.as_uri()+'?mode=ro',uri=True)) as connection:
        row=connection.execute('SELECT receipt FROM intent WHERE id=1').fetchone()
    if not row or not row[0] or hashlib.sha256(row[0].encode()).hexdigest()!=acknowledged['receiptSHA256']:
        raise ValueError('Continuation ACK receipt differs from durable digest')
    response=json.loads(row[0])
    if (journal_sha(before)!=request['journalSHA256'] or len(before['events'])!=2
            or old.inspect()!=request['old']['intent'] or old.inspect()['state']!='PENDING'
            or new.inspect()!=request['new']['intent'] or new.inspect()['state']!='ACKNOWLEDGED'
            or before['events'][-1]['payload']!=record['command']
            or before['events'][-1]['receipt']!=response['receipt']):
        raise ValueError('Fresh continuation reconciliation differs')
    duplicate=plant.step(record['command'])
    if not duplicate['replayed'] or plant.export()!=before:raise ValueError('Acknowledged duplicate changed plant')
    conflicting={**record['command'],'storagePowerKw':'2'}
    try:plant.step(conflicting)
    except ValueError:pass
    else:raise ValueError('Acknowledged identity accepted conflicting command')
    try:new.acknowledge(record,duplicate)
    except ValueError:pass
    else:raise ValueError('Acknowledged continuation rewritten')
    if old.inspect()!=request['old']['intent'] or new.inspect()!=request['new']['intent'] or plant.export()!=before:
        raise ValueError('Fresh continuation probe changed durable records')
    return {'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'journalSHA256':journal_sha(before),
        'events':2,'oldPendingPreserved':True,'componentDuplicateReplayed':True,'conflictingCommand':'REFUSED',
        'acknowledgementRewrite':'REFUSED','newCommandDispatched':False,'nativeLeaseRestored':False,'capabilityMinted':False}

def accounting(journal,pki,tls,*,steps=2,collector_name='continuation-collector'):
    if type(steps) is not int or steps not in (1,2):raise ValueError('One or two committed charge steps required')
    built=worker('BUILD_INITIALIZED',journal=journal)
    if not built['ok']:raise ValueError('Continuation accounting build refused')
    original=built['input'];payload={'factors':original['carbonLedger']['factors']}
    server,client=pki.paths('factor'),pki.paths(collector_name)
    received,transport,body_sha=provider_read(payload,context(tls,server,True),context(tls,client),pin(server['cert']),pin(client['cert']))
    evaluated=evaluate_received(original,received)
    if not evaluated['ok']:raise ValueError('Continuation accounting provider refused')
    refusals=[]
    for missing in range(steps):
        changed=deepcopy(payload);changed['factors'].pop(missing)
        supplied,trace,body=provider_read(changed,context(tls,server,True),context(tls,client),pin(server['cert']),pin(client['cert']))
        negative=evaluate_received(original,supplied)
        if negative['ok']:raise ValueError('Continuation accepted incomplete per-event factors')
        refusals.append({'missingEvent':journal['events'][missing]['eventSHA256'],'refused':True,
            'reason':negative.get('error'),'transport':trace,'bodySHA256':body})
    a=evaluated['result'];q=lambda x:F(int(x['numerator']),int(x['denominator']))
    checks={'openingEnergy':q(a['openingStoredKWh'])==F('3.6'),'closingEnergy':q(a['lastAppliedStoredKWh'])==F('3.6')+steps*F('.225'),
        'chargeInput':q(a['chargedInputAcKWh'])==steps*F('.25'),'conversionLoss':q(a['chargeConversionLossKWh'])==steps*F('.025'),
        'openingCarbon':q(a['openingCarriedGCO2e'])==400,'newChargeCarbon':q(a['newChargeAllocatedGCO2e'])==steps*25,
        'closingCarbon':q(a['remainingCarriedGCO2e'])==400+steps*25,'pccImports':q(a['sourceImportAccounting']['importedKWh'])==steps*F('.75'),
        'sourceEmissions':q(a['sourceImportAccounting']['allocatedEmissionsGCO2e'])==steps*75,
        'intensity':q(a['sourceImportAccounting']['intensityGCO2ePerKWh'])==100,
        'journalHeadBound':a['journalHeadSHA256']==journal['headSHA256'],('twoSteps' if steps==2 else 'oneStep'):len(a['steps'])==steps,
        'noAuthority':a['controlAction']=='DENY' and a['domainAdmission'] is False}
    if not all(checks.values()):raise ValueError('Continuation independent Fraction accounting differs')
    return {'result':'PASS','checks':checks,'allocation':a,'factorTransport':transport,'factorBodySHA256':body_sha,'factorRefusals':refusals,
        'oracle':f'Independent Python Fraction: {steps} quarter-hour 1 kW charge steps, 90 percent charge efficiency and 100 gCO2e/kWh import factor'}

def run_continuation(report,run,work,commands,args):
    from restarted_owner_qualification import spawn_owner,wait_workers_dead
    from process_reconciliation import build_request
    run,work=Path(run),Path(work);work.mkdir(mode=0o700);durable=build_request(report,run)
    plant=DurableStorageStore(Path(durable['plantDirectory']),durable['runId']);before=plant.export()
    common={k:durable[k] for k in ('plantDirectory','runId','journalSHA256','bootstrapPath','bootstrapSHA256','authorityDirectory')}
    common.update({'stateSHA256':plant.state_token()['expectedStateSHA256'],'commands':commands,
        'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),'localaiRoot':str(args.localai_root),'pkiDirectory':str(run/'pki')})
    pki=module('continuation_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('continuation_tls',args.localai_root/'services/api/core/lane_tls.py')
    authority=WriterAuthority(Path(durable['authorityDirectory']),json.loads((run/'bootstrap.json').read_text())['authorityId'])
    with environment({'RE_PKI_DIR':str(run/'pki')}):
        pki.issue('continuation-collector','client',[],[],None);pki.issue('continuation-sensor','server',[],['127.0.0.1'],None)
        old=spawn_owner({**common,'directory':str(work/'old-owner'),'epoch':'continuation.old','die':True,'continuationStage':'reserve'})
        wait_workers_dead(old['workerPids']);authority.revoke(old['enrollmentId'])
        negative=spawn_owner({**common,'directory':str(work/'stale-capability'),'epoch':'continuation.stale','die':False,
            'continuationStage':'stale','continuationOrigin':old});authority.revoke(negative['enrollmentId'])
        fresh=spawn_owner({**common,'directory':str(work/'new-owner'),'epoch':'continuation.new','die':False,
            'continuationStage':'commit','continuationOrigin':old});authority.revoke(fresh['enrollmentId'])
        after=plant.export()
        if (len({old['pid'],negative['pid'],fresh['pid'],os.getpid()})!=4 or old['writerRevision']==fresh['writerRevision']
                or set(old['workerPids'].values())&set(fresh['workerPids'].values()) or len(fresh['audit'])!=5
                or any(e['result']!='AGREES' or e['followersVote'] for e in fresh['audit'])
                or after['events'][:-1]!=before['events']):raise ValueError('Restart continuation native scope differs')
        for entry in (durable['old'],durable['new']):
            if CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']:
                raise ValueError('Continuation changed original reconciled intent')
        request={'plantDirectory':common['plantDirectory'],'runId':plant.run_id,'journalSHA256':journal_sha(after),
            'old':{k:old[k] for k in ('ledgerDirectory','writerRevision','intent')},
            'new':{k:fresh[k] for k in ('ledgerDirectory','writerRevision','intent')}}
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(request),capture_output=True,text=True,timeout=30)
        if child.returncode:raise ValueError('Continuation fresh inspector refused: '+child.stderr[-1000:])
        inspected=json.loads(child.stdout)
        if inspected['pid']==os.getpid() or inspected['parentPid']!=os.getpid():raise ValueError('Fresh inspector identity missing')
        allocated=accounting(after,pki,tls)
    result={'result':'PASS','kind':'TEST_ONLY_NATIVE_RESTART_CONTINUATION','oldOwnerPid':old['pid'],'freshOwnerPid':fresh['pid'],
        'oldWorkersTerminated':True,'staleCapability':negative['continuation'],'continuation':fresh['continuation'],
        'freshProcessReconciliation':inspected,'accounting':allocated,'originalIntentsPreserved':True,
        'followersVote':False,'domainAdmission':False,'deployedQuorumQualified':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit continuation inspection mode required')
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536:raise ValueError('Continuation inspection request exceeds bound')
    print(json.dumps(inspect_continuation(json.loads(raw))))
