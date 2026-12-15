#!/usr/bin/env python3
"""Fresh F01-F10 crash/inspection followed by explicit signed nominal retirement."""
from contextlib import contextmanager
from copy import copy,deepcopy
import base64,hashlib,json,os,shutil,subprocess,sys,time,uuid
from pathlib import Path
import run_r06_first_window as common
from nominal_reconciliation import NominalTarget,prepare,reconcile,inspect_reconciliation,stamp_original_checkpoint,PROFILE,DECISION
from specialist_behaviors import canonical,digest
from durable_storage import ROOT


def cases():
    values={}
    for i in range(1,9):
        flags={k:True for k,n in [('action_pending',3),('intent_pending',4),('plant_committed',5),('intent_acknowledged',6),('service_acknowledged',7),('source_removed',8)] if i>=n}
        if i==2:flags['utility_consumed']=False
        values['F%02d'%i]=flags
    from run_r06_authority_faults import CASES
    for case in CASES:values['F09-'+case]={'fault_case':case}
    from run_r06_restart_scope import ORIGINS,flags
    for origin in ORIGINS:values['F10-'+origin]={'restart_origin':origin,**flags(origin)}
    return values


def install_capture():
    import restarted_owner_qualification as runtime
    actual=runtime.worker_type;workers={};birth={};evidence={};original_write=common.write
    def remember(name,*args,**kw):
        worker=actual(name,*args,**kw);grant=args[0]
        if name not in ['lsp','scala','rust','go'] or worker._process.poll() is not None or worker.revision!=grant.revision():raise ValueError('Actual original native worker required')
        workers[name]=worker._process.pid
        evidence[name]={n:hashlib.sha256((worker.directory/n).read_bytes()).hexdigest() for n in ['config.json','peer-diagnostics.json']}
        if len(workers)==4:
            birth.update(stamp_original_checkpoint({'pid':os.getpid(),'workerPids':deepcopy(workers),'writerRevision':grant.revision()})['nominalProcessBoundary'])
            birth['workerCreationEvidenceSHA256']=digest(evidence)
        return worker
    runtime.worker_type=remember
    def write(path,value):
        if Path(path).name=='r06-checkpoint.json':
            if not birth or value['pid']!=os.getpid() or value['workerPids']!=workers or value['writerRevision']!=birth['writerRevision']:raise ValueError('Original live creation boundary missing')
            value=deepcopy(value);value['nominalProcessBoundary']=deepcopy(birth)
        return original_write(path,value)
    for module in list(sys.modules.values()):
        if getattr(module,'__dict__',{}).get('write') is original_write:module.write=write
    common.write=write


def child(request,inspect=False):
    selected=cases()[os.environ['EI_NOMINAL_RECONCILIATION_ORIGIN']]
    if not inspect:install_capture()
    if 'fault_case' in selected:
        import run_r06_authority_faults as fault
        return fault.inspect_child(request) if inspect else fault.crash_child(request)
    flags={k:v for k,v in selected.items() if k not in ['restart_origin']}
    if inspect:return common.inspect_child(request,**flags)
    if flags.get('action_pending'):
        from run_r06_action_pending import crash_child
        return crash_child(request,**{k:v for k,v in flags.items() if k!='action_pending'})
    return common.crash_child(request,**flags)


def disposition(folder,review,policy):
    target=NominalTarget.from_checkpoint(folder/'r06-private-request.json',folder/'r06-checkpoint.json');proposal=prepare(target)
    body={'kind':'TEST_ONLY_ACCOUNTABLE_NOMINAL_DISPOSITION','decisionId':str(uuid.uuid4()),'reviewerPrincipal':'TEST_ONLY_QUALIFICATION_ACTOR',
      'proposalSHA256':digest(proposal),'decision':DECISION,'rationale':'Explicit test-harness approval of this exact nominal fault scope; not an owner review decision',
      'competenceStatement':'Software qualification actor; not an independent engineering reviewer','conflictStatement':'Fixture authored by implementation team; no independence claimed',
      'issuedAtMs':int(time.time()*1000),'expiresAtMs':proposal['expiresAtMs']}
    signature=subprocess.run([review['openssl'],'dgst','-sha384','-sign',str(review['key'])],input=canonical(body),capture_output=True,check=True).stdout
    envelope={'payload':body,'signature':base64.b64encode(signature).decode()}
    common.write(folder/'nominal-proposal.json',proposal);common.write(folder/'nominal-decision.json',envelope)
    saved=common.load(folder/'r06-checkpoint.json');request=common.load(folder/'r06-private-request.json')
    files=[p for key in ['plantDirectory','ac01UtilityDirectory','authorityDirectory'] for p in Path(request[key]).glob('*.sqlite3')]
    if (Path(request['directory'])/'intent').exists():files.extend((Path(request['directory'])/'intent').glob('*.sqlite3'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    result=reconcile(target,proposal,envelope,policy,openssl=review['openssl']);stored=inspect_reconciliation(target)
    if result['receipt']!=stored:raise ValueError('Durable disposition readback differs')
    duplicate=reconcile(target,proposal,envelope,policy,openssl=review['openssl'])
    if not duplicate['idempotentReplay'] or duplicate['receipt']!=stored:raise ValueError('Lost-reply reconciliation duplicate differs')
    if before!={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}:raise ValueError('Reconciliation changed plant/intent/utility/authority')
    common.write(folder/'nominal-disposition-result.json',{'result':'PASS_EXPLICIT_NOMINAL_RECONCILIATION','receipt':stored,'idempotentReplayVerified':True,'otherStoreBytesUnchanged':True,
      'sourceBoundarySHA256':digest(saved['nominalProcessBoundary']),'actualOriginalWorkerBirthCaptured':True,'ownerReviewDecisionRecorded':False,'domainAdmission':False})
    return {'scope':stored['scope'],'outcome':stored['outcome'],'serviceStage':stored['serviceStage'],'receiptSHA256':digest(stored),'otherStoreBytesUnchanged':True,'ownerReviewDecisionRecorded':False}


def execute(args):
    from run_r06_authority_faults import VerifiedWorkerBuild
    root=args.work_dir;root.mkdir(mode=0o700);review=root/'reviewer';review.mkdir(mode=0o700)
    openssl=shutil.which('openssl')
    if not openssl:raise ValueError('Existing OpenSSL required')
    key,public=review/'fixture.key',review/'fixture-public.pem'
    subprocess.run([openssl,'genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(key)],check=True,capture_output=True);key.chmod(0o600)
    subprocess.run([openssl,'pkey','-in',str(key),'-pubout','-out',str(public)],check=True,capture_output=True)
    policy={'kind':'TEST_ONLY_NOMINAL_RECONCILIATION_REVIEW_POLICY','reviewers':{'TEST_ONLY_QUALIFICATION_ACTOR':{'enabled':True,'scope':PROFILE,'publicKeyFile':str(public),'publicKeyFileSHA256':hashlib.sha256(public.read_bytes()).hexdigest()}}}
    common.write(review/'fixture-policy.json',policy);cache=VerifiedWorkerBuild();results=[];started=time.monotonic()
    from run_sunspec_peer_probe import environment
    for name,selected in cases().items():
        local=copy(args);local.work_dir=root/name
        with environment({'EI_NOMINAL_RECONCILIATION_ORIGIN':name}):
            result=common.execute(local,driver_path=__file__,worker_build=cache,**selected)
        cache.verify();summary=disposition(local.work_dir,{'key':key,'openssl':openssl},policy);summary.update(origin=name,windowId=result['windowId']);results.append(summary)
        print(json.dumps({'origin':name,'result':'RECONCILED_RETIRED','outcome':summary['outcome']}),flush=True)
    value={'kind':'R06_PINNED_NOMINAL_RECONCILIATION_API_QUALIFICATION','result':'PASS_ALL_TEN_WINDOWS_WITH_EXPLICIT_DISPOSITION','executionInputCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
      'rows':results,'mappedWindows':10,'nativeOrigins':len(results),'oneVerifiedWorkerBuildReused':True,'elapsedSeconds':time.monotonic()-started,
      'fixtureApprovalKeysOnly':True,'ownerReviewDecisionRecorded':False,'independentReviewCompleted':False,'automaticRecoveryQualified':False,'fullAcceptanceCasesRun':0,'domainAdmission':False}
    common.write(root/'nominal-reconciliation-batch-result.json',value);return value


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ['--crash-child','--inspect-child']:child(common.load(sys.argv[2]),inspect=sys.argv[1]=='--inspect-child')
    else:
        from run_authenticated_joint import arguments
        parser=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:parser.add_argument('--'+name,action='store_true',required=True)
        result=execute(parser.parse_args());print(json.dumps({'result':result['result'],'nativeOrigins':result['nativeOrigins']}));raise SystemExit(2)
