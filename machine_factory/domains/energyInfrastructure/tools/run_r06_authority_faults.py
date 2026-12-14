#!/usr/bin/env python3
"""F09: actual authority/expiry refusals, abrupt stop and fresh inspection."""
from copy import deepcopy
import hashlib,json,os,sys,time
from pathlib import Path
from ac01_dispatch import ROOT
from ac01_utility_source import UtilityRequestSource
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import WriterGrant
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from native_observation_core import NativeObservationCore,build_native_library
from observation_inbox import ObservationInbox,configuration
from operating_service import OperatingServiceSession,inspect as service_inspect
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from run_r06_first_window import CRASH_EXIT,execute,load,write

CASES={
 'expire-before-begin':{'stage':'PROVISIONED','intent':'EMPTY','kind':'EXPIRY','boundary':'BEFORE_SERVICE_BEGIN','error':'Operating Source is not active','audit':[]},
 'revoke-before-begin':{'stage':'PROVISIONED','intent':'EMPTY','kind':'REVOCATION','boundary':'BEFORE_SERVICE_BEGIN','error':'Operating owner lease is not active','audit':[]},
 'expire-before-commit':{'stage':'ACTION_PENDING','intent':'PENDING','kind':'EXPIRY','boundary':'SECOND_PROTECTED_AUTHORIZATION_AFTER_CANDIDATE_UPDATE','error':'Prepared source or authority refused before commit','audit':['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK']},
 'revoke-before-commit-fence':{'stage':'ACTION_PENDING','intent':'PENDING','kind':'REVOCATION','boundary':'BEFORE_AUTHORITY_EXECUTION_FENCE','error':'Held writer revoked','audit':[]},
}

def case_spec(case):
    if case not in CASES:raise ValueError('Explicit F09 fault case required')
    return deepcopy(CASES[case])

def boot_for(request):return AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))

def inject(session,request,case):
    spec=case_spec(case);first=session.core.source_state();grant=session.grant
    if not first['registered'] or first['source']['active'] is not True or not grant.durable_active():raise ValueError('Fault injection requires a live Source and durable authority')
    started=time.monotonic_ns()
    if spec['kind']=='EXPIRY':
        deadline=time.monotonic()+2
        while session.core.source_state()['source']['active'] and time.monotonic()<deadline:time.sleep(.01)
        if session.core.source_state()['source']['active']:raise ValueError('Actual Source did not expire')
        if not grant.durable_active() or time.monotonic()>=grant.expires_monotonic:raise ValueError('Expiry probe confounded by owner-grant loss')
    else:boot_for(request).admin().revoke(grant.enrollment_id)
    attempts=[session.core.attempt_simulation(),session.core.attempt_simulation()]
    return {'kind':spec['kind'],'boundary':spec['boundary'],'firstSource':first,'sourceAfterFault':session.core.source_state(),
      'ownerGrantActiveAfterFault':grant.durable_active(),'ownerGrantWallLifetimeStillValid':time.monotonic()<grant.expires_monotonic,
      'attempts':attempts,'startedMonotonicNs':started,'finishedMonotonicNs':time.monotonic_ns(),
      'nativeScope':'OWNER_CPP_CORE_ONLY','isolatedTTLOrNativeLeaseCausationQualified':False}

def validate_checkpoint(value,case):
    spec=case_spec(case)
    if value.get('kind')!='R06_AUTHORITY_FAULT_CRASH_CHECKPOINT' or value.get('faultCase')!=case:raise ValueError('F09 checkpoint identity differs')
    fault=value['fault'];first=fault['firstSource'];after=fault['sourceAfterFault'];attempts=fault['attempts']
    if fault['kind']!=spec['kind'] or fault['boundary']!=spec['boundary'] or first['registered'] is not True or first['source']['active'] is not True or not after['registered'] or first['sourceId']!=after['sourceId']:raise ValueError('F09 injection boundary differs')
    if len(attempts)!=2 or any(r['simulationInvoked'] is not False or r['controlAction']!='DENY' for r in attempts) or attempts[0]['simulationCallbacks']!=attempts[1]['simulationCallbacks']:raise ValueError('Actual native refusal without callback growth required')
    if spec['kind']=='EXPIRY':
        if fault['ownerGrantActiveAfterFault'] is not True or after['source']['active'] is not False or attempts[0]['reason']!='SOURCE_OR_LEASE_INVALID':raise ValueError('Expiry denial is confounded')
    elif fault['ownerGrantActiveAfterFault'] is not False or attempts[0]['reason']!='OWNER_INVALID_AT_USE':raise ValueError('Actual owner revocation denial required')
    if fault['ownerGrantWallLifetimeStillValid'] is not True or fault['nativeScope']!='OWNER_CPP_CORE_ONLY' or fault['isolatedTTLOrNativeLeaseCausationQualified'] is not False:raise ValueError('Fault scope cannot be promoted')
    if value['error']!=spec['error'] or value['plantEventCount']!=0 or value['stateSHA256']!=value['expectedStateSHA256'] or value['journalSHA256']!=value['expectedJournalSHA256']:raise ValueError('Fault changed the plant or wrong refusal')
    rows=value['service'];utility=value['utility'];receipt=utility['lastReceipt']
    if len(rows)!=1 or rows[0]['stage']!=spec['stage'] or rows[0]['scope']!=value['writerRevision'] or utility['nextStep']!=1 or not receipt:raise ValueError('Fault service/utility/scope join differs')
    if receipt['statement']['stateSHA256']!=value['stateSHA256'] or receipt['statement']['journalSHA256']!=value['journalSHA256']:raise ValueError('Fault utility state join differs')
    if value['intentState']!=spec['intent'] or value['gatewayReuseRefused'] is not (spec['intent']=='PENDING'):raise ValueError('Fault intent/one-shot gateway differs')
    if spec['intent']=='EMPTY':
        if value['intent'] is not None or value['intentCommand'] is not None or value['adapterCalls']!=0 or len(rows[0]['events'])!=1:raise ValueError('Begin refusal reached command execution')
    else:
        from command_intent_store import digest
        event=rows[0]['events'][-1];expected={'plantBindingSHA256':event['plantBindingSHA256'],'command':event['command']}
        if len(rows[0]['events'])!=2 or event['event']!='GOVERNED_ACTION_PENDING' or event['utilityRequestSHA256']!=receipt['requestSHA256'] or event['command']['id']!=receipt['statement']['commandId'] or value['intentCommand']!=expected or value['intent']!={'commandSHA256':digest(expected),'state':'PENDING','receiptSHA256':None} or value['adapterCalls']!=1:raise ValueError('Commit refusal command join differs')
    if case=='expire-before-commit' and fault.get('commandDeadlineExpired') is not True:raise ValueError('Coupled commit expiry must observe the actual command deadline')
    audit=value['transactionAudit']
    if [r['event'] for r in audit]!=spec['audit']:raise ValueError('Fault transaction audit differs')
    if audit and (audit[0]['beforeJournalSHA256']!=value['journalSHA256'] or audit[1]['transactionReadbackMatched'] is not True):raise ValueError('Speculative update/rollback not proven')
    return value

def crash_child(request):
    import restarted_owner_qualification as runtime
    from scoped_simulation_command import ScopedSimulationCommand
    case=request['r06AuthorityFault'];spec=case_spec(case);state={'workers':{},'protectedCalls':0,'gatewayReuseRefused':False}
    actual_init=OperatingServiceSession.__init__;actual_begin=OperatingServiceSession.begin;actual_worker=runtime.worker_type
    actual_gate_init=ScopedSimulationCommand.__init__;actual_execute=ScopedSimulationCommand.execute
    actual_qualified=ScopedSimulationCommand._qualified;actual_adapter_execute=PreparedProtectedStorageAdapter.execute
    def init(self,*args,**kwargs):actual_init(self,*args,**kwargs);state['service']=self
    def worker(name,*args,**kwargs):
        value=actual_worker(name,*args,**kwargs);state['workers'][name]=value._process.pid;return value
    def gate_init(self,*args,**kwargs):actual_gate_init(self,*args,**kwargs);state['gate']=self
    def begin(self,profile):
        if spec['boundary']=='BEFORE_SERVICE_BEGIN':
            state['fault']=inject(self,request,case)
            try:actual_begin(self,profile)
            except ValueError as error:capture(str(error))
            raise ValueError('Authority fault failed to block service begin')
        return actual_begin(self,profile)
    def qualified(self):
        state['protectedCalls']+=1
        if case=='expire-before-commit' and state['protectedCalls']==2:
            state['fault']=inject(state['service'],request,case)
            while time.monotonic()<self._deadline:time.sleep(.01)
            state['fault']['commandDeadlineExpired']=time.monotonic()>=self._deadline
        return actual_qualified(self)
    def adapter_execute(self,command,authorize):
        if case=='revoke-before-commit-fence':state['fault']=inject(state['service'],request,case)
        return actual_adapter_execute(self,command,authorize)
    def gate_execute(self,capability):
        try:return actual_execute(self,capability)
        except ValueError as error:
            if 'fault' not in state:raise
            try:actual_execute(self,self.capability())
            except ValueError as reuse:
                if str(reuse)!='Command capability already consumed':raise
                state['gatewayReuseRefused']=True
            else:raise ValueError('Faulted gateway reused')
            capture(str(error))
    def capture(error):
        session=state['service'];grant=session.grant;plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
        ledger=CommandIntentStore(Path(request['directory'])/'intent',grant.revision());utility=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],plant_binding(plant))
        if len(state['workers'])!=4:raise ValueError('Four reference worker processes required')
        gate=state.get('gate');record={'kind':'R06_AUTHORITY_FAULT_CRASH_CHECKPOINT','faultCase':case,'fault':state['fault'],'error':error,
          'pid':os.getpid(),'processGroupId':os.getpgrp(),'parentPid':os.getppid(),'workerPids':state['workers'],
          'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
          'utility':utility.inspect(),'service':service_inspect(Path(request['ac01OperatingServiceDirectory'])),
          'nativeSource':session.core.source_state(),'journalSHA256':journal_sha(plant.export()),'expectedJournalSHA256':request['journalSHA256'],
          'stateSHA256':plant.state_token()['expectedStateSHA256'],'expectedStateSHA256':request['stateSHA256'],'plantEventCount':len(plant.export()['events']),
          'intent':ledger.inspect(),'intentState':'EMPTY' if ledger.inspect() is None else ledger.inspect()['state'],'intentCommand':ledger.command(),
          'gatewayReuseRefused':state['gatewayReuseRefused'],'adapterCalls':0 if gate is None else gate.adapter_calls,
          'transactionAudit':[] if gate is None else gate._persistent_adapter.transaction_audit,
          'authorityId':grant.authority.authority_id,'enrollmentId':grant.enrollment_id,'scope':grant.scope(),'writerRevision':grant.revision(),
          'inboxDirectory':str(Path(request['directory'])/'inbox'),
          'inboxConfiguration':ObservationInbox(Path(request['directory'])/'inbox',configuration(grant.certificate_sha256,30000,simulator_epoch=grant.epoch,reading_profile='REF01_COUPLED')).config}
        validate_checkpoint(record,case);write(Path(request['checkpoint']),record);os._exit(CRASH_EXIT)
    OperatingServiceSession.__init__=init;OperatingServiceSession.begin=begin;runtime.worker_type=worker
    ScopedSimulationCommand.__init__=gate_init;ScopedSimulationCommand._qualified=qualified;ScopedSimulationCommand.execute=gate_execute
    PreparedProtectedStorageAdapter.execute=adapter_execute
    runtime.owner(request);raise ValueError('Authority fault boundary was not reached')

def verify_revoked_authority(boot,saved):
    from writer_authority import WriterAuthority
    authority=WriterAuthority(boot.authority_directory,boot.authority_id)
    if saved['authorityId']!=boot.authority_id or authority.is_active(saved['enrollmentId'],saved['scope']):raise ValueError('Old faulted authority not revoked')


def inspect_child(request):
    from run_sunspec_peer_probe import module,environment,pin
    from projection_tls import session
    pki=module('r06_fault_inspect_pki',Path(request['ciRoot'])/'scripts/lib/re_pki.py')
    profile=json.loads((Path(request['ciRoot'])/'config/transport-profile.json').read_text());case=request['r06AuthorityFault'];spec=case_spec(case)
    if hashlib.sha256(Path(request['checkpoint']).read_bytes()).hexdigest()!=request['checkpointSHA256']:raise ValueError('Fault checkpoint changed')
    saved=load(request['checkpoint']);validate_checkpoint(saved,case)
    if saved['sourceManifestSHA256']!=hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest():raise ValueError('Frozen fault package required')
    with environment({'RE_PKI_DIR':request['pkiDirectory']}),session(pki.paths('projection'),pki.paths('ac01-collector'),profile):
        plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);before=plant.export();boot=boot_for(request)
        verify_revoked_authority(boot,saved)
        utility=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],plant_binding(plant))
        ledger=CommandIntentStore(Path(request['directory'])/'intent',saved['writerRevision']);services=service_inspect(Path(request['ac01OperatingServiceDirectory']))
        def unchanged():
            return (plant.export()==before and journal_sha(before)==saved['journalSHA256'] and not before['events'] and plant.state_token()['expectedStateSHA256']==saved['stateSHA256'] and utility.inspect()==saved['utility'] and ledger.inspect()==saved['intent'] and ledger.command()==saved['intentCommand'] and service_inspect(Path(request['ac01OperatingServiceDirectory']))==saved['service'])
        if not unchanged():raise ValueError('Fault durable records changed')
        try:utility.consume(request['ac01UtilityEvidence'],request['ac01UtilityCertificate'],request['stateSHA256'],request['journalSHA256'],0,saved['utility']['lastEvaluationMs'])
        except ValueError as error:
            if str(error)!='Utility replay, order or clock regression refused':raise
        else:raise ValueError('Consumed fault utility replayed')
        reservation_refused=False
        if spec['intent']=='PENDING':
            for command in [saved['intentCommand'],{**saved['intentCommand'],'command':{**saved['intentCommand']['command'],'id':'r06-fault-replacement-only'}}]:
                try:ledger.reserve(command)
                except ValueError as error:
                    if str(error)!='Command slot consumed; reconcile before any new scope':raise
                else:raise ValueError('Fault intent slot reused')
            reservation_refused=True
        old=ObservationInbox(Path(saved['inboxDirectory']),saved['inboxConfiguration'])
        try:WriterGrant.issue_test_only(old,boot.scoped_ingress(saved['scope']),lease_ms=1000)
        except ValueError:pass
        else:raise ValueError('Faulted writer regranted')
        root=Path(request['inspectionDirectory']);root.mkdir(mode=0o700)
        with build_native_library(Path(request['cppRoot'])) as (library,provenance):
            meter=pki.paths('meter');inbox=ObservationInbox.create(root/'negative-inbox',configuration(pin(meter['cert']),30000,simulator_epoch='r06.f09.'+case,reading_profile='REF01_COUPLED'))
            scope=WriterGrant.scope_for(inbox);enrollment=boot.admin().enroll_test_only(scope);grant=WriterGrant.issue_test_only(inbox,boot.scoped_ingress(scope),lease_ms=1000)
            core=NativeObservationCore(library,grant,operating_service=True)
            try:
                core.bind_owner(grant.durable_active);cold=core.attempt_simulation()
                if cold['simulationInvoked'] or cold['simulationCallbacks']!=0:raise ValueError('Inspection restored native permission')
                try:OperatingServiceSession(Path(request['ac01OperatingServiceDirectory']),core,grant,plant_binding(plant))
                except ValueError as error:
                    if str(error)!='Existing operating Source/action requires retirement or reconciliation':raise
                else:raise ValueError('Fault scope reused')
                if core.source_state(retire=True)['registered']:raise ValueError('Negative test Source removal failed')
            finally:core.revoke();core.close();boot.admin().revoke(enrollment)
        if not unchanged():raise ValueError('Inspection changed faulted records')
        result={'kind':'R06_AUTHORITY_FAULT_FRESH_INSPECTION','result':'PASS_STOP_INSPECT_NO_REPLAY','faultCase':case,'pid':os.getpid(),'deadOwnerPid':saved['pid'],
          'plantEventCount':0,'serviceStage':spec['stage'],'intentState':spec['intent'],'serviceScopeStillBlocked':True,'utilityConsumedPreserved':True,'utilityReplayRefused':True,
          'oldWriterRegrantRefused':True,'reservationProbesPerformed':spec['intent']=='PENDING','reservationRewriteRefused':reservation_refused,'nativeColdAttempt':cold,
          'negativeTestSourceRemoved':True,'commandDispatched':False,'capabilityRestored':False,'intentOrServiceAckWritten':False,'serviceRetired':False,'domainAdmission':False,'cppProvenance':provenance}
        validate_inspection(result,case);write(root/'result.json',result);return result

def validate_inspection(result,case):
    spec=case_spec(case)
    if result.get('result')!='PASS_STOP_INSPECT_NO_REPLAY' or result.get('faultCase')!=case or result.get('plantEventCount')!=0 or result.get('serviceStage')!=spec['stage'] or result.get('intentState')!=spec['intent']:raise ValueError('Unjoined authority fault inspection')
    for key in ['serviceScopeStillBlocked','utilityConsumedPreserved','utilityReplayRefused','oldWriterRegrantRefused','negativeTestSourceRemoved']:
        if result.get(key) is not True:raise ValueError('Missing fault refusal: '+key)
    for key in ['commandDispatched','capabilityRestored','intentOrServiceAckWritten','serviceRetired','domainAdmission']:
        if result.get(key) is not False:raise ValueError('Fault inspection cannot promote '+key)
    for key in ['reservationProbesPerformed','reservationRewriteRefused']:
        if result.get(key) is not (spec['intent']=='PENDING'):raise ValueError('Empty intent must not be reserved for a probe')
    if result.get('nativeColdAttempt',{}).get('simulationInvoked') is not False or result['nativeColdAttempt'].get('simulationCallbacks')!=0:raise ValueError('Fault cold inspection invoked action')
    return result

class VerifiedWorkerBuild:
    """Reuse one task-owned build only while its complete file inventory is unchanged."""
    def __init__(self):self.directory=None
    @staticmethod
    def inventory(root):
        return {p.relative_to(root).as_posix():{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'mode':p.stat().st_mode&0o777}
                for p in sorted(root.rglob('*')) if p.is_file()}
    def verify(self):
        if self.directory is None or self.inventory(self.directory)!=self.files:raise ValueError('Task-owned worker build changed; no reuse')
    def __call__(self,args,work):
        from build_role_workers import build
        selected={k:str(v) for k,v in vars(args).items() if k not in ['work_dir','fault_case','batch']}
        reused=self.directory is not None
        if reused:
            if selected!=self.arguments:raise ValueError('Worker build arguments changed')
            self.verify();work.mkdir(mode=0o700)
            (work/'role-worker-provenance.json').write_bytes(self.provenance_bytes)
        else:
            self.commands,self.provenance=build(args,work);self.directory=work;self.arguments=selected
            self.provenance_bytes=(work/'role-worker-provenance.json').read_bytes();self.files=self.inventory(work)
        receipt={'kind':'R06_TASK_OWNED_BUILD_REUSE_NOT_REBUILD','reused':reused,'originDirectory':str(self.directory),
          'fileCount':len(self.files),'fileInventorySHA256':hashlib.sha256(json.dumps(self.files,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
          'originProvenanceSHA256':hashlib.sha256(self.provenance_bytes).hexdigest()}
        write(work.parent/'r06-build-reuse.json',receipt)
        return deepcopy(self.commands),deepcopy(self.provenance)

def execute_batch(args):
    import copy
    root=args.work_dir;root.mkdir(mode=0o700);cache=VerifiedWorkerBuild();results=[]
    for case in CASES:
        selected=copy.copy(args);selected.work_dir=root/case
        result=execute(selected,driver_path=__file__,fault_case=case,worker_build=cache);cache.verify();results.append(result)
    from run_r06_source_removed import __file__ as adjacent_driver
    selected=copy.copy(args);selected.work_dir=root/'adjacent-f08'
    adjacent=execute(selected,driver_path=adjacent_driver,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True,worker_build=cache)
    cache.verify()
    result={'kind':'R06_F09_FOUR_AUTHORITY_FAULTS_AND_ADJACENT_REGRESSION_NOT_ACCEPTANCE','result':'PASS_STOP_INSPECT_PENDING_RECONCILIATION',
      'faultCases':[{'case':r['faultCase'],'result':r['result'],'inspectionPid':r['inspection']['pid']} for r in results],
      'executionInputCommit':results[0]['executionInputCommit'],'adjacentWindow':adjacent['windowId'],'adjacentResult':adjacent['result'],
      'oneVerifiedWorkerBuildReused':True,'workerBuildFileCount':len(cache.files),'allWindowsQualified':False,'automaticRecoveryQualified':False,'domainAdmission':False,'fullAcceptanceCasesRun':0}
    write(root/'r06-authority-faults-batch-result.json',result);return result

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request)
        else:inspect_child(request)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute_batch(p.parse_args());print(json.dumps({'result':result['result'],'cases':len(result['faultCases']),'allWindowsQualified':False}));raise SystemExit(2)
