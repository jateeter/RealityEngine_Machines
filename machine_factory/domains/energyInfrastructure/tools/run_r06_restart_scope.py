#!/usr/bin/env python3
"""F10: fresh explicit enrollment cannot inherit an unfinished operating scope."""
import copy,hashlib,json,os,sys
from pathlib import Path
from command_intent_store import CommandIntentStore
from scoped_simulation_command import ScopedSimulationCommand
from run_r06_first_window import execute,inspect_child,load,write
from run_r06_authority_faults import VerifiedWorkerBuild

ORIGINS={'pending-source-present':{'intent':'PENDING','service':'ACTION_PENDING','events':0,'sourceRemoved':False},
         'ack-source-removed':{'intent':'ACKNOWLEDGED','service':'ACKNOWLEDGED','events':1,'sourceRemoved':True}}

def origin_spec(origin):
    if origin not in ORIGINS:raise ValueError('Explicit F10 origin required')
    return copy.deepcopy(ORIGINS[origin])

def reject_old_intent_binding(core,grant,ledger,state):
    if not isinstance(ledger,CommandIntentStore) or ledger.scope==grant.revision():raise ValueError('Distinct fresh writer and actual old intent required')
    try:ScopedSimulationCommand(core,grant,state,intent_store=ledger)
    except ValueError as error:
        if str(error)!='Command intent/native scope mismatch':raise
    else:raise ValueError('Fresh writer inherited the old intent')
    return True

def probe_fresh_identity(core,grant,saved,ledger,state,origin):
    spec=origin_spec(origin);source=core.source_state();sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
    if saved['intentState']!=spec['intent'] or saved['service'][0]['stage']!=spec['service'] or saved['plantEventCount']!=spec['events']:raise ValueError('Restart origin state differs')
    if grant.enrollment_id==saved['enrollmentId'] or grant.revision()==saved['writerRevision'] or grant.epoch==saved['scope']['epoch'] or source['sourceId']==saved['nativeSource']['sourceId']:raise ValueError('Fresh restart identity must differ')
    if not grant.durable_active() or not source['registered'] or source['source']['active']:raise ValueError('Fresh enrollment must remain cold')
    if grant.certificate_sha256!=saved['scope']['certificateSHA256']:raise ValueError('Restart must isolate scope from certificate changes')
    if dict(grant.pins)!=saved['scope']['sourcePins']:raise ValueError('Restart must isolate identity from source-code changes')
    reject_old_intent_binding(core,grant,ledger,state)
    after=core.attempt_simulation()
    if after['simulationInvoked'] or after['simulationCallbacks']!=0:raise ValueError('Scope rejection restored native permission')
    proof={'kind':'R06_FRESH_EXPLICIT_ENROLLMENT_SCOPE_PROOF','origin':origin,'pid':os.getpid(),'deadOwnerPid':saved['pid'],
      'oldEnrollmentSHA256':sha(saved['enrollmentId']),'freshEnrollmentSHA256':sha(grant.enrollment_id),
      'oldWriterRevision':saved['writerRevision'],'freshWriterRevision':grant.revision(),
      'oldEpochSHA256':sha(saved['scope']['epoch']),'freshEpochSHA256':sha(grant.epoch),
      'oldSourceIdSHA256':sha(saved['nativeSource']['sourceId']),'freshSourceIdSHA256':sha(source['sourceId']),
      'oldSourceRegisteredAtCheckpoint':saved['nativeSource']['registered'],'freshSourceRegistered':True,'freshSourceActive':False,
      'nativeScope':'FRESH_OWNER_CPP_CORE_ONLY','sameCertificatePin':True,'explicitFreshEnrollmentActive':True,'samePinnedSourceCode':True,'oldIntentScopeBindingRefused':True,
      'freshCommandCapabilityMinted':False,'oldCapabilityRestored':False,'oldCommandDispatched':False,
      'oldLeaseRestored':False,'operationalAuthorizationIssued':False,'nativeAfterScopeProbe':after}
    validate_identity_proof(proof,origin);return proof

def validate_identity_proof(proof,origin):
    spec=origin_spec(origin)
    if proof.get('kind')!='R06_FRESH_EXPLICIT_ENROLLMENT_SCOPE_PROOF' or proof.get('origin')!=origin or proof.get('pid')==proof.get('deadOwnerPid'):raise ValueError('Distinct F10 process and origin required')
    for old,new in [('oldEnrollmentSHA256','freshEnrollmentSHA256'),('oldWriterRevision','freshWriterRevision'),('oldEpochSHA256','freshEpochSHA256'),('oldSourceIdSHA256','freshSourceIdSHA256')]:
        if not isinstance(proof.get(old),str) or len(proof[old])!=64 or not isinstance(proof.get(new),str) or len(proof[new])!=64 or proof[old]==proof[new]:raise ValueError('Fresh identity join differs: '+old)
    if proof.get('oldSourceRegisteredAtCheckpoint') is not (not spec['sourceRemoved']):raise ValueError('Restart Source history differs')
    if proof.get('nativeScope')!='FRESH_OWNER_CPP_CORE_ONLY':raise ValueError('Restart native scope cannot be promoted')
    for key in ['sameCertificatePin','freshSourceRegistered','explicitFreshEnrollmentActive','samePinnedSourceCode','oldIntentScopeBindingRefused']:
        if proof.get(key) is not True:raise ValueError('Missing fresh enrollment proof: '+key)
    for key in ['freshSourceActive','freshCommandCapabilityMinted','oldCapabilityRestored','oldCommandDispatched','oldLeaseRestored','operationalAuthorizationIssued']:
        if proof.get(key) is not False:raise ValueError('Restart cannot promote '+key)
    after=proof.get('nativeAfterScopeProbe',{})
    if after.get('simulationInvoked') is not False or after.get('simulationCallbacks')!=0:raise ValueError('Restart scope probe invoked native action')
    return proof

def validate_restart_result(result,origin):
    spec=origin_spec(origin);validate_identity_proof(result.get('restartIdentityProof',{}),origin)
    if result.get('serviceStage')!=spec['service'] or result.get('intentState')!=spec['intent'] or result.get('plantEventCount')!=spec['events']:raise ValueError('Restart durable origin differs')
    if result['restartIdentityProof']['pid']!=result['pid'] or result['restartIdentityProof']['deadOwnerPid']!=result['deadOwnerPid']:raise ValueError('Restart process join differs')
    for key in ['serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved','freshNegativeTestEnrollmentIssuedAndRevoked']:
        if result.get(key) is not True:raise ValueError('Restart did not retain blocked scope: '+key)
    for key in ['nativeLeaseRestored','commandCapabilityMinted','commandDispatched','automaticServiceRetirementPerformed','domainAdmission']:
        if result.get(key) is not False:raise ValueError('Restart cannot restore '+key)
    return result

def flags(origin):
    return dict(action_pending=True,intent_pending=True,**({'plant_committed':True,'intent_acknowledged':True,'service_acknowledged':True,'source_removed':True} if origin_spec(origin)['sourceRemoved'] else {}))

def execute_batch(args):
    root=args.work_dir;root.mkdir(mode=0o700);cache=VerifiedWorkerBuild();results=[]
    for origin in ORIGINS:
        selected=copy.copy(args);selected.work_dir=root/origin
        result=execute(selected,driver_path=__file__,restart_origin=origin,worker_build=cache,**flags(origin));cache.verify();results.append(result)
    result={'kind':'R06_F10_TWO_RESTART_ORIGINS_NOT_ACCEPTANCE','result':'PASS_STOP_INSPECT_PENDING_RECONCILIATION',
      'executionInputCommit':results[0]['executionInputCommit'],'origins':[{'origin':r['restartOrigin'],'result':r['result'],'inspectionPid':r['inspection']['pid']} for r in results],
      'oneVerifiedWorkerBuildReused':True,'allWindowsQualified':False,'automaticRecoveryQualified':False,'fullAcceptanceCasesRun':0,'domainAdmission':False}
    write(root/'r06-restart-batch-result.json',result);return result

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2]);origin=request['r06RestartOrigin'];selected=flags(origin)
        if sys.argv[1]=='--crash-child':
            from run_r06_action_pending import crash_child
            crash_child(request,**({'source_removed':True} if origin_spec(origin)['sourceRemoved'] else {'intent_pending':True}))
        else:inspect_child(request,**selected)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute_batch(p.parse_args());print(json.dumps({'result':result['result'],'origins':len(result['origins']),'allWindowsQualified':False}));raise SystemExit(2)
