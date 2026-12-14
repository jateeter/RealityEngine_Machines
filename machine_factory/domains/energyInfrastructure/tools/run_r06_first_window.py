#!/usr/bin/env python3
"""Real owner death after utility commit; fresh inspection, never automatic recovery."""
from copy import deepcopy
import hashlib,importlib.util,json,os,signal,subprocess,sys,time
from pathlib import Path
from ac01_dispatch import ROOT
from ac01_utility_source import UtilityRequestSource
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import WriterGrant
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from native_observation_core import NativeObservationCore,build_native_library
from observation_inbox import ObservationInbox,configuration
from operating_service import OperatingServiceSession,inspect as service_inspect
from process_reconciliation import journal_sha
from r06_order_audit import audit

CRASH_EXIT=89

def write(path,value):
    raw=json.dumps(value,indent=2).encode()+b'\n'
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def load(path):
    p=Path(path);s=p.lstat()
    if p.is_symlink() or not p.is_file() or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>1048576:raise ValueError('Private owned bounded input required')
    return json.loads(p.read_text())

def crash_child(request, *, utility_consumed=True):
    import restarted_owner_qualification as runtime
    state={'workers':{}};actual_init=OperatingServiceSession.__init__;actual_consume=UtilityRequestSource.consume;actual_worker=runtime.worker_type
    def session_init(self,*args,**kwargs):actual_init(self,*args,**kwargs);state['service']=self
    def worker(name,*args,**kwargs):
        value=actual_worker(name,*args,**kwargs);state['workers'][name]=value._process.pid;return value
    def consumed(self,*args,**kwargs):
        receipt=actual_consume(self,*args,**kwargs) if utility_consumed else None # F02 stops before the real method body
        session=state['service'];plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);source=session.core.source_state()
        services=service_inspect(Path(request['ac01OperatingServiceDirectory']))
        if len(services)!=1 or services[0]['stage']!='PROVISIONED' or not source['registered'] or source['source']['active'] or len(state['workers'])!=4:
            raise ValueError('Fault point is not the actual inactive PROVISIONED operating boundary')
        denied=session.core.attempt_simulation()
        if denied['simulationInvoked'] or denied['simulationCallbacks']!=0 or (Path(request['directory'])/'intent').exists():raise ValueError('Action/intent reached before crash point')
        utility_state=self.inspect()
        if not utility_consumed and utility_state!={'nextStep':0,'lastEvaluationMs':-1,'lastReceipt':None}:raise ValueError('Pre-intake utility state is not pristine')
        inbox=ObservationInbox(Path(request['directory'])/'inbox',configuration(session.grant.certificate_sha256,30000,simulator_epoch=session.grant.epoch,reading_profile='REF01_COUPLED'))
        record={'kind':'R06_ACTUAL_UTILITY_COMMIT_CRASH_CHECKPOINT' if utility_consumed else 'R06_PRE_INTAKE_CRASH_CHECKPOINT','pid':os.getpid(),'processGroupId':os.getpgrp(),'parentPid':os.getppid(),'workerPids':state['workers'],
          'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'phase':'UTILITY_CONSUMED_SERVICE_PROVISIONED_BEFORE_ADAPTER_PREPARATION' if utility_consumed else 'SERVICE_PROVISIONED_BEFORE_UTILITY_CONSUME_BODY','utilityConsumeBodyInvocations':1 if utility_consumed else 0,'utility':utility_state,'utilityReceipt':receipt,'service':services,
          'nativeSource':source,'nativeAttempt':denied,'journalSHA256':journal_sha(plant.export()),'stateSHA256':plant.state_token()['expectedStateSHA256'],
          'plantEventCount':len(plant.export()['events']),'intentExists':False,'authorityId':session.grant.authority.authority_id,
          'enrollmentId':session.grant.enrollment_id,'scope':session.grant.scope(),'writerRevision':session.grant.revision(),
          'inboxDirectory':str(Path(request['directory'])/'inbox'),'inboxConfiguration':inbox.config}
        write(Path(request['checkpoint']),record)
        os._exit(CRASH_EXIT) # no finally, no service retirement, no normal worker close
    OperatingServiceSession.__init__=session_init;UtilityRequestSource.consume=consumed;runtime.worker_type=worker
    runtime.owner(request)
    raise ValueError('Requested crash window was not reached')

def verify_checkpoint_source(saved,root=ROOT, *, utility_consumed=True, action_pending=False, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False):
    if source_removed and not service_acknowledged:raise ValueError('Source removal requires service ACK')
    if service_acknowledged and not intent_acknowledged:raise ValueError('Service ACK requires intent ACK')
    if intent_acknowledged and not plant_committed:raise ValueError('Intent ACK requires committed plant')
    if plant_committed and not intent_pending:raise ValueError('Committed plant requires a reserved intent')
    if intent_pending and not action_pending:raise ValueError('Reserved intent requires ACTION_PENDING service')
    kind='R06_ACTUAL_UTILITY_COMMIT_CRASH_CHECKPOINT' if utility_consumed else 'R06_PRE_INTAKE_CRASH_CHECKPOINT'
    if action_pending:kind='R06_ACTION_PENDING_CRASH_CHECKPOINT'
    if intent_pending:kind='R06_INTENT_PENDING_CRASH_CHECKPOINT'
    if plant_committed:kind='R06_PLANT_COMMITTED_CRASH_CHECKPOINT'
    if intent_acknowledged:kind='R06_INTENT_ACK_CRASH_CHECKPOINT'
    if service_acknowledged:kind='R06_SERVICE_ACK_CRASH_CHECKPOINT'
    if source_removed:kind='R06_SOURCE_REMOVED_CRASH_CHECKPOINT'
    if saved.get('kind')!=kind or saved.get('sourceManifestSHA256')!=hashlib.sha256((root/'asset-manifest.json').read_bytes()).hexdigest():
        raise ValueError('Recovery inspection requires the frozen checkpoint source package; no rebind or reseed')


def inspect_child(request, *, utility_consumed=True, action_pending=False, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False):
    if source_removed and not service_acknowledged:raise ValueError('Source removal requires service ACK')
    if service_acknowledged and not intent_acknowledged:raise ValueError('Service ACK requires intent ACK')
    if intent_acknowledged and not plant_committed:raise ValueError('Intent ACK requires committed plant')
    if plant_committed and not intent_pending:raise ValueError('Committed plant requires a reserved intent')
    if intent_pending and not action_pending:raise ValueError('Reserved intent requires ACTION_PENDING service')
    from run_sunspec_peer_probe import module,environment
    from projection_tls import session
    pki=module('r06_inspection_channel_pki',Path(request['ciRoot'])/'scripts/lib/re_pki.py')
    profile=json.loads((Path(request['ciRoot'])/'config/transport-profile.json').read_text())
    with environment({'RE_PKI_DIR':request['pkiDirectory']}):
        with session(pki.paths('projection'),pki.paths('ac01-collector'),profile):
            return _inspect_state(request,utility_consumed=utility_consumed,action_pending=action_pending,intent_pending=intent_pending,plant_committed=plant_committed,intent_acknowledged=intent_acknowledged,service_acknowledged=service_acknowledged,source_removed=source_removed)


def _inspect_state(request, *, utility_consumed=True, action_pending=False, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False):
    if source_removed and not service_acknowledged:raise ValueError('Source removal requires service ACK')
    if service_acknowledged and not intent_acknowledged:raise ValueError('Service ACK requires intent ACK')
    if intent_acknowledged and not plant_committed:raise ValueError('Intent ACK requires committed plant')
    if plant_committed and not intent_pending:raise ValueError('Committed plant requires a reserved intent')
    if intent_pending and not action_pending:raise ValueError('Reserved intent requires ACTION_PENDING service')
    from run_sunspec_peer_probe import module,environment,pin
    if hashlib.sha256(Path(request['checkpoint']).read_bytes()).hexdigest()!=request['checkpointSHA256']:raise ValueError('Checkpoint bytes changed')
    saved=load(request['checkpoint']);verify_checkpoint_source(saved,utility_consumed=utility_consumed,action_pending=action_pending,intent_pending=intent_pending,plant_committed=plant_committed,intent_acknowledged=intent_acknowledged,service_acknowledged=service_acknowledged,source_removed=source_removed);plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);before=plant.export()
    boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))
    from writer_authority import WriterAuthority
    authority=WriterAuthority(Path(request['authorityDirectory']),boot.authority_id)
    if saved['authorityId']!=boot.authority_id:raise ValueError('Checkpoint authority differs')
    if authority.is_active(saved['enrollmentId'],saved['scope']):raise ValueError('Dead owner not revoked by supervisor')
    utility=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],plant_binding(plant));services=service_inspect(Path(request['ac01OperatingServiceDirectory']))
    ledger=None
    if action_pending:
        from run_r06_action_pending import validate_checkpoint
        from command_intent_store import CommandIntentStore
        if plant_committed:
            from run_r06_plant_committed import validate_checkpoint as validate_committed
            if intent_acknowledged:
                from run_r06_intent_ack import validate_checkpoint as validate_ack
                if service_acknowledged:
                    from run_r06_service_ack import validate_checkpoint as validate_service_ack
                    if source_removed:
                        from run_r06_source_removed import validate_checkpoint as validate_removed
                        validate_removed(saved)
                    else:validate_service_ack(saved)
                else:validate_ack(saved)
            else:validate_committed(saved)
        else:validate_checkpoint(saved,intent_pending=intent_pending)
        ledger=CommandIntentStore(Path(request['directory'])/'intent',saved['writerRevision'])
        if intent_pending:
            if ledger.inspect()!=saved['intent'] or ledger.command()!=saved['intentCommand']:raise ValueError('Reserved intent changed')
        elif ledger.inspect() is not None or ledger.command() is not None:raise ValueError('Pending service must retain an empty intent slot')
    if utility.inspect()!=saved['utility'] or services!=saved['service'] or journal_sha(before)!=saved['committedJournalSHA256' if plant_committed else 'journalSHA256'] or (not plant_committed and before['events']) or (not action_pending and (Path(request['directory'])/'intent').exists()):raise ValueError('Interrupted durable records changed')
    completion=None
    if plant_committed:
        from fenced_storage_adapter import reconcile
        if before!=saved['plantJournal'] or plant.observe()!=saved['plantObservation'] or plant.state_token()['expectedStateSHA256']!=saved['committedStateSHA256']:raise ValueError('Committed plant readback changed')
        completion=reconcile(ledger,plant)
        if completion['result']!='MATCHING_SIMULATED_COMPLETION_FOUND' or completion['matchedEventSHA256']!=before['events'][0]['eventSHA256'] or completion['permissionRestored'] or completion['commandRetried']:raise ValueError('Exact read-only completion join required')
    if utility_consumed:
        try:utility.consume(request['ac01UtilityEvidence'],request['ac01UtilityCertificate'],request['stateSHA256'],request['journalSHA256'],0,saved['utility']['lastEvaluationMs'])
        except ValueError as error:
            if str(error)!='Utility replay, order or clock regression refused':raise
        else:raise ValueError('Consumed utility step replayed')
    elif saved['utility']!={'nextStep':0,'lastEvaluationMs':-1,'lastReceipt':None} or saved['utilityConsumeBodyInvocations']!=0:
        raise ValueError('Pre-intake fixture has already consumed utility')
    if intent_pending:
        for command in [saved['intentCommand'],{**saved['intentCommand'],'command':{**saved['intentCommand']['command'],'id':'r06-negative-replacement-only'}}]:
            try:ledger.reserve(command)
            except ValueError as error:
                if str(error)!='Command slot consumed; reconcile before any new scope':raise
            else:raise ValueError('Pending intent reservation reused')
    if intent_acknowledged:
        from run_r06_intent_ack import read_ack_receipt
        if read_ack_receipt(ledger)!=saved['intentReceipt']:raise ValueError('Stored ACK receipt changed')
        for receipt in [saved['adapterResponse'],{'replacement':'r06-negative-only'}]:
            try:ledger.acknowledge(saved['intentCommand'],receipt)
            except ValueError as error:
                if str(error)!='No matching pending command':raise
            else:raise ValueError('ACK receipt overwritten')
    old=ObservationInbox(Path(saved['inboxDirectory']),saved['inboxConfiguration'])
    try:WriterGrant.issue_test_only(old,boot.scoped_ingress(saved['scope']),lease_ms=1000)
    except ValueError:pass
    else:raise ValueError('Old writer authority restored')
    root=Path(request['inspectionDirectory']);root.mkdir(mode=0o700)
    pki=module('r06_inspect_pki',Path(request['ciRoot'])/'scripts/lib/re_pki.py')
    restart_proof=None
    with environment({'RE_PKI_DIR':request['pkiDirectory']}),build_native_library(Path(request['cppRoot'])) as (library,provenance):
        meter=pki.paths('meter');inbox=ObservationInbox.create(root/'negative-inbox',configuration(pin(meter['cert']),30000,simulator_epoch='r06.negative.only',reading_profile='REF01_COUPLED'))
        scope=WriterGrant.scope_for(inbox);enrollment=boot.admin().enroll_test_only(scope);grant=WriterGrant.issue_test_only(inbox,boot.scoped_ingress(scope),lease_ms=1000)
        core=NativeObservationCore(library,grant,operating_service=True)
        try:
            core.bind_owner(grant.durable_active);cold=core.attempt_simulation();source=core.source_state()
            if cold['simulationInvoked'] or cold['simulationCallbacks'] or source['source']['active']:raise ValueError('Fresh inspection restored a Source lease')
            if request.get('r06RestartOrigin') is not None:
                from run_r06_restart_scope import probe_fresh_identity
                restart_proof=probe_fresh_identity(core,grant,saved,ledger,plant.state_token()['expectedStateSHA256'],request['r06RestartOrigin'])
            try:OperatingServiceSession(Path(request['ac01OperatingServiceDirectory']),core,grant,plant_binding(plant))
            except ValueError as error:
                if str(error)!='Existing operating Source/action requires retirement or reconciliation':raise
            else:raise ValueError('Unfinished service scope silently reused')
            removed=core.source_state(retire=True)
            if removed['registered']:raise ValueError('Owned negative-test Source removal failed')
        finally:core.revoke();core.close();boot.admin().revoke(enrollment)
    if plant.export()!=before or utility.inspect()!=saved['utility'] or service_inspect(Path(request['ac01OperatingServiceDirectory']))!=services:raise ValueError('Inspection mutated interrupted records')
    if ledger is not None:
        if intent_pending:
            if ledger.inspect()!=saved['intent'] or ledger.command()!=saved['intentCommand']:raise ValueError('Inspection changed reserved intent')
        elif ledger.inspect() is not None or ledger.command() is not None:raise ValueError('Inspection reserved an intent')
    if intent_acknowledged and read_ack_receipt(ledger)!=saved['intentReceipt']:raise ValueError('Inspection changed ACK receipt')
    result={'kind':'R06_FRESH_PROCESS_INSPECTION_ONLY','result':'PASS_STOP_INSPECT_NO_REPLAY','pid':os.getpid(),'deadOwnerPid':saved['pid'],
       'utilityState':saved['utility'],'utilityConsumedPreserved':utility_consumed,'utilityUnconsumedPreserved':not utility_consumed,'utilityReplayProbePerformed':utility_consumed,'plantEventCount':1 if plant_committed else 0,'plantCompletionPreserved':plant_committed,'readOnlyReconciliation':completion,'intentExists':action_pending,'intentAckReceiptPreserved':intent_acknowledged,'intentAckRewriteRefused':intent_acknowledged,'intentAcksPerformedByInspector':0,'serviceAcksPerformedByInspector':0,'intentState':'ACKNOWLEDGED' if intent_acknowledged else 'PENDING' if intent_pending else 'EMPTY' if action_pending else 'ABSENT','intentReserved':intent_pending,'intentReservationPreserved':intent_pending,'intentReplayReservationRefused':intent_pending,'intentReplacementRefused':intent_pending,'intentReservationsPerformedByInspector':0,'originalSourceRemovalCheckpointVerified':source_removed,'originalSourceRemovalScope':'OWNER_CPP_CORE_BEFORE_OWNER_DEATH' if source_removed else 'NOT_QUALIFIED','retiredTransitionPerformedByInspector':False,'serviceAckPreserved':service_acknowledged,'serviceRetirementPerformed':False,'serviceStage':'ACKNOWLEDGED' if service_acknowledged else 'ACTION_PENDING' if action_pending else 'PROVISIONED','serviceScopeStillBlocked':True,
       'oldWriterRegrantRefused':True,'utilityReplayRefused':utility_consumed,'utilityReplayProbeClock':'CONSUMPTION_EVALUATION_TIME_ISOLATES_REPLAY_FROM_EXPIRY' if utility_consumed else 'NOT_PROBED_UNCONSUMED_REQUEST_NOT_SUBMITTED','nativeColdAttempt':cold,'negativeTestSourceRemoved':True,'restartIdentityProof':restart_proof,
       'freshNegativeTestEnrollmentIssuedAndRevoked':True,'oldNativeSourceLifetime':'OWNER_PROCESS_TERMINATED_IN_PROCESS_SOURCE_INSTANCE',
       'activeSourceTTLExpiryQualified':False,'automaticServiceRetirementPerformed':False,'commandCapabilityMinted':False,'commandDispatched':False,
       'nativeLeaseRestored':False,'domainAdmission':False,'cppProvenance':provenance}
    write(root/'result.json',result);return result

def validate_inspection(result, *, utility_consumed=True, action_pending=False, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False):
    if source_removed and not service_acknowledged:raise ValueError('Source removal requires service ACK')
    if service_acknowledged and not intent_acknowledged:raise ValueError('Service ACK requires intent ACK')
    if intent_acknowledged and not plant_committed:raise ValueError('Intent ACK requires committed plant')
    if plant_committed and not intent_pending:raise ValueError('Committed plant requires a reserved intent')
    if intent_pending and not action_pending:raise ValueError('Reserved intent requires ACTION_PENDING service')
    if result.get('result')!='PASS_STOP_INSPECT_NO_REPLAY' or type(result.get('plantEventCount')) is not int or result.get('plantEventCount')!=(1 if plant_committed else 0) or result.get('serviceStage')!=('ACKNOWLEDGED' if service_acknowledged else 'ACTION_PENDING' if action_pending else 'PROVISIONED'):raise ValueError('Unjoined stopped recovery state')
    for field in ['serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved']+(['utilityConsumedPreserved','utilityReplayRefused'] if utility_consumed else ['utilityUnconsumedPreserved']):
        if result.get(field) is not True:raise ValueError('Missing recovery refusal: '+field)
    if action_pending and (result.get('intentExists') is not True or result.get('intentState')!=('ACKNOWLEDGED' if intent_acknowledged else 'PENDING' if intent_pending else 'EMPTY') or result.get('intentReserved') is not intent_pending):raise ValueError('Pending service inspection requires an existing empty intent store')
    if intent_pending:
        for key in ['intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
            if result.get(key) is not True:raise ValueError('Missing reserved-intent refusal: '+key)
        if result.get('intentReservationsPerformedByInspector')!=0:raise ValueError('Inspector reserved a new command')
    for field in ([] if action_pending else ['intentExists'])+['commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']:
        if result.get(field) is not False:raise ValueError('Recovery evidence cannot promote '+field)
    if not utility_consumed and any(result.get(k) is not False for k in ['utilityConsumedPreserved','utilityReplayRefused','utilityReplayProbePerformed']):raise ValueError('Pre-intake inspection cannot consume or claim replay qualification')
    if not utility_consumed and result.get('utilityState')!={'nextStep':0,'lastEvaluationMs':-1,'lastReceipt':None}:raise ValueError('Pre-intake inspection requires unchanged pristine utility state')
    if plant_committed:
        completion=result.get('readOnlyReconciliation',{})
        if result.get('plantCompletionPreserved') is not True or completion.get('result')!='MATCHING_SIMULATED_COMPLETION_FOUND' or completion.get('permissionRestored') is not False or completion.get('commandRetried') is not False:raise ValueError('Committed completion cannot authorize retry')
    if intent_acknowledged:
        if result.get('intentAckReceiptPreserved') is not True or result.get('intentAckRewriteRefused') is not True or result.get('intentAcksPerformedByInspector')!=0 or result.get('serviceAcksPerformedByInspector')!=0:raise ValueError('Inspection cannot invent or replace an ACK')
    if service_acknowledged and (result.get('serviceAckPreserved') is not True or result.get('serviceRetirementPerformed') is not False):raise ValueError('Service ACK cannot imply retirement')
    if source_removed and (result.get('originalSourceRemovalCheckpointVerified') is not True or result.get('originalSourceRemovalScope')!='OWNER_CPP_CORE_BEFORE_OWNER_DEATH' or result.get('retiredTransitionPerformedByInspector') is not False):raise ValueError('Source absence cannot retire the service')
    cold=result.get('nativeColdAttempt',{})
    if cold.get('simulationInvoked') is not False or cold.get('simulationCallbacks')!=0:raise ValueError('Cold native inspection invoked an action')
    return result


def terminate_owned_group(pgid):
    # Only groups created by this qualifier with start_new_session=True.
    try:os.killpg(pgid,signal.SIGTERM)
    except ProcessLookupError:return
    for _ in range(50):
        raw=subprocess.check_output(['/bin/ps','-axo','pgid=,pid=,stat='],text=True)
        live=[r for r in raw.splitlines() if len(r.split())>=3 and r.split()[0]==str(pgid) and not r.split()[2].startswith('Z')]
        if not live:return
        time.sleep(.1)
    raise ValueError('Owned recovery auxiliary group did not terminate')


class ExpectedWindowStop(Exception):pass

def execute(args, *, driver_path=__file__, utility_consumed=True, action_pending=False, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False, fault_case=None, worker_build=None, restart_origin=None):
    if source_removed and not service_acknowledged:raise ValueError('Source removal requires service ACK')
    if service_acknowledged and not intent_acknowledged:raise ValueError('Service ACK requires intent ACK')
    if intent_acknowledged and not plant_committed:raise ValueError('Intent ACK requires committed plant')
    if plant_committed and not intent_pending:raise ValueError('Committed plant requires a reserved intent')
    if intent_pending and not action_pending:raise ValueError('Reserved intent requires ACTION_PENDING service')
    from restarted_owner_qualification import wait_workers_dead
    from pinned_package_fence import source_snapshot
    pins=source_snapshot()
    references={name:subprocess.check_output(['git','-C',str(getattr(args,name+'_root')),'rev-parse','HEAD'],text=True).strip() for name in ['cpp','lsp','scala','rust','go']}
    order=audit();path=ROOT/'tools/run_ac01_dispatch.py';spec=importlib.util.spec_from_file_location('_r06_nominal',path);nominal=importlib.util.module_from_spec(spec);spec.loader.exec_module(nominal)
    if worker_build is not None:nominal.build=worker_build
    if fault_case is not None:
        from run_r06_authority_faults import case_spec
        case_spec(fault_case)
    captured={}
    def intercept(request):
        if request['ac01Step']!=0:raise ValueError('Only the first pre-action window is selected')
        request=deepcopy(request);request.update(checkpoint=str(args.work_dir/'r06-checkpoint.json'),inspectionDirectory=str(args.work_dir/'r06-inspection'))
        if fault_case is not None:request['r06AuthorityFault']=fault_case
        if restart_origin is not None:request['r06RestartOrigin']=restart_origin
        request_path=args.work_dir/'r06-private-request.json';write(request_path,request)
        with (args.work_dir/'r06-crash-child.log').open('w') as log:
            child=subprocess.Popen([sys.executable,str(driver_path),'--crash-child',str(request_path)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:code=child.wait(timeout=240)
            except BaseException:
                terminate_owned_group(child.pid);child.wait(timeout=10);raise
        try:
            if code!=CRASH_EXIT:raise ValueError('Crash child did not reach the requested fault; inspect retained log')
            saved=load(request['checkpoint'])
            if saved['pid']!=child.pid or saved['processGroupId']!=child.pid:raise ValueError('Crash owner group ownership differs')
            wait_workers_dead(saved['workerPids']) # prove socket-loss termination before auxiliary cleanup
        finally:terminate_owned_group(child.pid)
        boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']));boot.admin().revoke(saved['enrollmentId'])
        inspection_request={**request,'checkpointSHA256':hashlib.sha256(Path(request['checkpoint']).read_bytes()).hexdigest()}
        inspection_path=args.work_dir/'r06-inspection-request.json';write(inspection_path,inspection_request)
        with (args.work_dir/'r06-inspection.log').open('w') as log:
            inspector=subprocess.Popen([sys.executable,str(driver_path),'--inspect-child',str(inspection_path)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:inspect_code=inspector.wait(timeout=300)
            finally:terminate_owned_group(inspector.pid)
        if inspect_code!=0:raise ValueError('Fresh inspection failed; inspect retained log')
        if fault_case is not None:
            from run_r06_authority_faults import validate_inspection as validate_fault
            result=validate_fault(load(Path(request['inspectionDirectory'])/'result.json'),fault_case)
        else:
            result=validate_inspection(load(Path(request['inspectionDirectory'])/'result.json'),utility_consumed=utility_consumed,action_pending=action_pending,intent_pending=intent_pending,plant_committed=plant_committed,intent_acknowledged=intent_acknowledged,service_acknowledged=service_acknowledged,source_removed=source_removed)
        if restart_origin is not None:
            from run_r06_restart_scope import validate_restart_result
            validate_restart_result(result,restart_origin)
        if result['pid'] in (saved['pid'],os.getpid()):raise ValueError('Distinct recovery inspection process required')
        captured.update(checkpoint=saved,inspection=result,exitCode=code)
        raise ExpectedWindowStop('R06 expected crash window completed; nominal schedule deliberately not continued')
    nominal.spawn_owner=intercept
    try:nominal.execute(args)
    except ExpectedWindowStop:pass
    if not captured:raise ValueError('No actual recovery evidence')
    if source_snapshot()!=pins or audit()!=order:raise ValueError('Recovery input source drift')
    for name,commit in references.items():
        repo=getattr(args,name+'_root')
        if subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()!=commit or subprocess.check_output(['git','-C',str(repo),'status','--porcelain'],text=True).strip():raise ValueError('Reference source changed: '+name)
    result={'kind':'R06_FIRST_WINDOW_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE' if utility_consumed else 'R06_PRE_INTAKE_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE','result':'PASS_STOP_INSPECT_PENDING_RECONCILIATION','windowId':'R06-F01' if utility_consumed else 'R06-F02',
       'executionInputCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'sourcePins':pins,'referenceCommits':references,'orderAudit':order,'checkpoint':captured['checkpoint'],'inspection':captured['inspection'],'ownerExitCode':captured['exitCode'],
       'quorumQualificationPerformed':False,'referenceWorkersOnly':True,'ownedAuxiliaryGroupCleanup':True,'workersTerminatedOnOwnerLoss':True,'nominalScheduleDeliberatelyStopped':True,'allWindowsQualified':False,
       'fullAcceptanceCasesRun':0,'automaticRecoveryQualified':False,'domainAdmission':False}
    if action_pending:result.update(kind='R06_ACTION_PENDING_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F03')
    if intent_pending:result.update(kind='R06_INTENT_PENDING_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F04')
    if plant_committed:result.update(kind='R06_PLANT_COMMITTED_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F05')
    if intent_acknowledged:result.update(kind='R06_INTENT_ACK_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F06')
    if service_acknowledged:result.update(kind='R06_SERVICE_ACK_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F07')
    if source_removed:result.update(kind='R06_SOURCE_REMOVED_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F08')
    if fault_case is not None:result.update(kind='R06_AUTHORITY_FAULT_ACTUAL_CRASH_AND_INSPECTION_NOT_ACCEPTANCE',windowId='R06-F09',faultCase=fault_case)
    if restart_origin is not None:result.update(kind='R06_FRESH_ENROLLMENT_RESTART_NOT_ACCEPTANCE',windowId='R06-F10',restartOrigin=restart_origin)
    write(args.work_dir/('r06-restart-scope-result.json' if restart_origin is not None else 'r06-authority-fault-result.json' if fault_case is not None else 'r06-source-removed-result.json' if source_removed else 'r06-service-ack-result.json' if service_acknowledged else 'r06-intent-ack-result.json' if intent_acknowledged else 'r06-plant-committed-result.json' if plant_committed else 'r06-intent-pending-result.json' if intent_pending else 'r06-action-pending-result.json' if action_pending else 'r06-first-window-result.json' if utility_consumed else 'r06-pre-intake-result.json'),result);return result

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2]);crash_child(request) if sys.argv[1]=='--crash-child' else inspect_child(request)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        r=execute(p.parse_args());print(json.dumps({'result':r['result'],'allWindowsQualified':False}));raise SystemExit(2)
