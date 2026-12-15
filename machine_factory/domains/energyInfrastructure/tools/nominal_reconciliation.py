"""Explicitly approved local nominal reconciliation; no command replay or regrant.

The only writes are one atomic service/audit transaction. Other stores remain
read-locked through commit. Trusted owner-private inputs are not rollback-proof.
"""
from contextlib import ExitStack,closing
from copy import deepcopy
from dataclasses import dataclass
import hashlib,json,os,sqlite3,time,uuid,subprocess,sys
from pathlib import Path
from ac01_dispatch import load_scenario
from ac01_electrical import initialization
from authenticated_observation_ingress import source_pins
from authority_bootstrap import AuthorityBootstrap
from durable_storage import ROOT,private_path,DurableStorageStore,evaluate,encode as journal_encode
from operating_service import contract
from operating_reconciliation import _snapshot,_json,assess
from preintent_reconciliation import assess_preintent,_signed_request
from reconciliation_removal_witness import revocation_snapshot
from run_r06_first_window import load
from specialist_behaviors import canonical,digest
from specialist_certification import verify_envelope

PROFILE='PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION'
DECISION='RETIRE_NOMINAL_SCOPE_WITHOUT_REPLAY'
TABLE='nominal_reconciliation'

def _checkpoint(phase):pass  # trusted test harness may inject abrupt process exit

def _now():return int(time.time()*1000)

def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def host_boot_identity():
    if sys.platform=='darwin':
        boot=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.boottime'],text=True).strip()
    else:boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return digest({'host':os.uname().nodename,'boot':boot})


def stamp_original_checkpoint(value):
    """Called in the original owner before its abrupt exit, never after death."""
    if value.get('pid')!=os.getpid() or set(value.get('workerPids',{}))!={'lsp','scala','rust','go'}:raise ValueError('Original capturing owner required')
    pids=[value['pid'],*value['workerPids'].values()]
    if len(set(pids))!=5 or any(type(p) is not int or p<=1 or _ended(p) for p in pids):raise ValueError('All original processes must exist at capture')
    result=deepcopy(value);result['nominalProcessBoundary']={'profile':PROFILE,'hostBootSHA256':host_boot_identity(),
      'processes':dict(cpp=value['pid'],**value['workerPids']),
      'sourceCreationPins':{name:_sha(ROOT/name) for name in ['tools/native_observation_core.cpp','tools/voter_bridge/worker.lisp','tools/voter_bridge/Worker.scala','tools/follower_worker/worker.rs','tools/follower_worker/worker.go']},
      'externalActuationBindings':[],'writerRevision':value['writerRevision'],'capture':'ORIGINAL_LIVE_OWNER_BEFORE_EXIT'}
    return result


@dataclass(frozen=True)
class NominalTarget:
    request_path:Path
    checkpoint_path:Path
    request_sha:str
    checkpoint_sha:str

    @classmethod
    def from_checkpoint(cls,request_path,checkpoint_path):
        r,c=Path(request_path),Path(checkpoint_path);load(r);load(c)
        target=cls(r,c,_sha(r),_sha(c));target.inputs();return target

    def inputs(self):
        if _sha(self.request_path)!=self.request_sha or _sha(self.checkpoint_path)!=self.checkpoint_sha:raise ValueError('Original owner inputs changed')
        request,saved=load(self.request_path),load(self.checkpoint_path)
        if any(request.get(k) is not True for k in ['ac01ElectricalCoupling','ac01DynamicRamp','ac01OperatingService']) or request.get('ac01Step')!=0 or request.get('ac01ScenarioSHA256')!=load_scenario()[1]:raise ValueError('Pinned nominal first-window scope required')
        if saved['sourceManifestSHA256']!=_sha(ROOT/'asset-manifest.json') or saved['scope']['sourcePins']!=dict(source_pins()):raise ValueError('Original frozen package required; no migration or rebind')
        if set(saved['workerPids'])!={'lsp','scala','rust','go'}:raise ValueError('All four original reference workers required')
        pids=[saved['pid'],*saved['workerPids'].values()]
        if len(set(pids))!=5 or any(type(p) is not int or p<=1 or p==os.getpid() for p in pids):raise ValueError('Five distinct original process identities required')
        boundary=saved.get('nominalProcessBoundary',{})
        if boundary.get('profile')!=PROFILE or boundary.get('hostBootSHA256')!=host_boot_identity() or boundary.get('writerRevision')!=saved['writerRevision'] or boundary.get('processes')!=dict(cpp=saved['pid'],**saved['workerPids']) or boundary.get('externalActuationBindings')!=[] or boundary.get('capture')!='ORIGINAL_LIVE_OWNER_BEFORE_EXIT':raise ValueError('Original same-boot local-only process boundary required')
        names=['tools/native_observation_core.cpp','tools/voter_bridge/worker.lisp','tools/voter_bridge/Worker.scala','tools/follower_worker/worker.rs','tools/follower_worker/worker.go']
        if boundary.get('sourceCreationPins')!={name:_sha(ROOT/name) for name in names}:raise ValueError('Original isolated in-memory Source implementations differ')
        expected=contract()[0]['nativeSourcePrefix']+saved['writerRevision'][:12]
        if saved['nativeSource']['sourceId']!=expected or len(saved['service'])!=1 or saved['service'][0]['scope']!=saved['writerRevision']:raise ValueError('Original operating Source/service scope differs')
        boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))
        if boot.authority_id!=saved['authorityId']:raise ValueError('Pinned original authority differs')
        return request,saved

    def identity(self):return digest({'profile':PROFILE,'requestSHA256':self.request_sha,'checkpointSHA256':self.checkpoint_sha})


def _ended(pid):
    try:os.kill(pid,0)
    except ProcessLookupError:return True
    except PermissionError:raise ValueError('Original process state unknown')
    return False  # alive, zombies and PID reuse all keep the scope blocked


def checkpoint_intent_exists(saved):
    if 'intentExists' in saved:
        if type(saved['intentExists']) is not bool:raise ValueError('Explicit original intent existence required')
        return saved['intentExists']
    # The original F09 producer explicitly opens a ledger and records its state,
    # but predates the separate existence flag. Never infer an empty/missing DB.
    if saved.get('kind')!='R06_AUTHORITY_FAULT_CRASH_CHECKPOINT' or not {'intentState','intent','intentCommand'}<=set(saved):raise ValueError('Original intent existence evidence missing')
    state,record,command=saved['intentState'],saved['intent'],saved['intentCommand']
    if state=='EMPTY' and record is None and command is None:return True
    if state=='PENDING' and isinstance(command,dict) and record=={'commandSHA256':digest(command),'state':'PENDING','receiptSHA256':None}:return True
    raise ValueError('Legacy fault intent evidence is contradictory')


def _snapshot_nominal(stack,service_db,target):
    if type(target) is not NominalTarget:raise ValueError('Trusted original owner target required')
    request,saved=target.inputs();scope=saved['writerRevision'];profile,sha=contract()
    meta=service_db.execute('SELECT id,binding,contract FROM service_meta').fetchall()
    rows=service_db.execute('SELECT scope,contract,stage,events FROM service ORDER BY scope').fetchall()
    selected=[r for r in rows if r[0]==scope]
    if len(selected)!=1 or selected[0][1]!=sha or selected[0][2] not in ['PROVISIONED','ACTION_PENDING','ACKNOWLEDGED']:raise ValueError('Unfinished original service required')
    if selected[0][2]!=saved['service'][0]['stage'] or _json(selected[0][3])!=saved['service'][0]['events']:raise ValueError('Original checkpoint/service changed')
    pids=[saved['pid'],*saved['workerPids'].values()]
    if not all(_ended(p) for p in pids):raise ValueError('Original isolated native processes not all ended')
    revocation=stack.enter_context(revocation_snapshot(request['authorityDirectory'],saved['authorityId'],saved['enrollmentId'],saved['scope'],scope))
    if revocation['terminalRevocationPresent'] is not True:raise ValueError('Committed original revocation required')
    plant_path,plant=_snapshot(stack,request['plantDirectory'],['SELECT id,payload,digest FROM journal'])
    _,utility=_snapshot(stack,request['ac01UtilityDirectory'],['SELECT id,config,next_step,last_evaluated,last_receipt FROM utility'])
    binding=digest({'privateStorePath':str(plant_path.resolve()),'runId':request['runId']})
    if meta!=[(1,binding,sha)]:raise ValueError('Original service plant/contract differs')
    if len(plant[0])!=1 or plant[0][0][0]!=1:raise ValueError('Existing complete plant journal required')
    text,plant_sha=plant[0][0][1:]
    if hashlib.sha256(text.encode()).hexdigest()!=plant_sha:raise ValueError('Plant digest differs')
    if plant_sha!=saved.get('committedJournalSHA256',saved['journalSHA256']):raise ValueError('Original checkpoint/plant changed')
    journal=_json(text);restored=evaluate(request['runId'],'OBSERVE',journal)
    if restored['journal']!=journal or journal.get('initialization')!=initialization() or len(journal['events'])>1:raise ValueError('Pinned local coupled nominal journal required')
    opening=deepcopy(journal)
    if opening['events']:opening['headSHA256']=opening['events'][0]['previousSHA256'];opening['events']=[]
    initial_state=evaluate(request['runId'],'STATE_TOKEN',opening)['result']['expectedStateSHA256']
    if request['stateSHA256']!=initial_state or request['journalSHA256']!=hashlib.sha256(journal_encode(opening).encode()).hexdigest():raise ValueError('Original utility/opening plant join differs')
    signed,request_sha=_signed_request(request['ac01UtilityEvidence'],request['ac01UtilityCertificate'],request['ac01UtilitySignerSHA256'],binding,initial_state,request['journalSHA256'])
    if len(utility[0])!=1:raise ValueError('Original utility replay state required')
    _,config,next_step,evaluated,receipt_text=utility[0][0];body=signed['statement']
    expected_config={'signerSHA256':request['ac01UtilitySignerSHA256'],'plantBindingSHA256':binding,'scenarioSHA256':body['scenarioSHA256'],'candidateSHA256':body['candidateSHA256']}
    if config!=canonical(expected_config).decode():raise ValueError('Utility configuration differs')
    intent_dir=Path(request['directory'])/'intent';intent=None
    intent_exists=checkpoint_intent_exists(saved)
    if bool(intent_dir.exists() or intent_dir.is_symlink()) is not intent_exists:raise ValueError('Original intent existence changed')
    if not intent_exists:
        assessment=assess_preintent(request['ac01OperatingServiceDirectory'],request['directory'],request['plantDirectory'],request['ac01UtilityDirectory'],scope,request['runId'],request['ac01UtilitySignerSHA256'],request['ac01UtilityCertificate'],request['ac01UtilityEvidence'])
        if intent_dir.exists() or intent_dir.is_symlink():raise ValueError('Unexpected pre-intent storage')
    else:
        _,intent=_snapshot(stack,intent_dir,['SELECT id,value FROM scope','SELECT id,command,command_sha,state,receipt,receipt_sha FROM intent'])
        if 'intent' in saved:
            observed=None if not intent[1] else {'commandSHA256':intent[1][0][2],'state':intent[1][0][3],'receiptSHA256':intent[1][0][5]}
            observed_command=None if not intent[1] else _json(intent[1][0][1],2048)
            if observed!=saved['intent'] or observed_command!=saved.get('intentCommand'):raise ValueError('Original checkpoint/intent changed')
        assessment=assess(request['ac01OperatingServiceDirectory'],intent_dir,request['plantDirectory'],scope,request['runId'])
        receipt=_json(receipt_text,16384)
        expected_receipt={'kind':'CONSUMED_TEST_ONLY_UTILITY_REQUEST','step':0,'requestSHA256':request_sha,'signerSHA256':request['ac01UtilitySignerSHA256'],'statement':body,'operationallyAuthorized':False}
        if next_step!=1 or receipt!=expected_receipt or type(evaluated) is not int or not 0<=evaluated-body['issuedAtMs']<=120000:raise ValueError('Consumed utility/action join differs')
        events=_json(selected[0][3]);expected_command={'id':body['commandId'],'storagePowerKw':body['storagePowerKw'],'expectedStateSHA256':initial_state}
        if selected[0][2]!='PROVISIONED' and (events[1]['command']!=expected_command or events[1]['utilityRequestSHA256']!=request_sha):raise ValueError('Service/signed utility command differs')
        if journal['events'] and (journal['events'][0]['operation']!='STEP' or journal['events'][0]['payload']!=expected_command):raise ValueError('Unexpected nominal plant event')
    if {'nextStep':next_step,'lastEvaluationMs':evaluated,'lastReceipt':None if receipt_text is None else _json(receipt_text)}!=saved['utility']:raise ValueError('Original checkpoint/utility changed')
    committed=bool(journal['events'])
    if committed and assessment['classification'] not in ['PENDING_MATCHING_COMPLETION_NO_ACK','ACK_MATCHING_COMPLETION_SERVICE_PENDING','ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED']:raise ValueError('Committed completion lacks exact intent/service/readback joins')
    outcome='COMMITTED_ACK_MISSING_RETAINED' if committed and assessment['intentState']=='PENDING' else 'COMMITTED_ACK_PRESERVED' if committed else 'ABORTED_NO_LOCAL_COMMIT'
    stable_revocation={k:v for k,v in revocation.items() if k!='observedAtMs'}
    evidence={'service':rows,'meta':meta,'plant':plant,'intent':intent,'utility':utility,'revocation':stable_revocation,'assessment':assessment}
    return {'profile':PROFILE,'scope':scope,'targetSHA256':target.identity(),'sourceManifestSHA256':_sha(ROOT/'asset-manifest.json'),'scenarioSHA256':load_scenario()[1],'serviceContractSHA256':sha,'plantBindingSHA256':binding,
      'expectedServiceStage':selected[0][2],'expectedServiceEventsSHA256':digest(_json(selected[0][3])),
      'evidenceSHA256':digest(evidence),'outcome':outcome,'classification':assessment['classification'],
      'nativeResourceFate':'ALL_FIVE_ORIGINAL_ISOLATED_PROCESSES_ENDED','externalActuationScope':'NONE_LOCAL_SIMULATOR_ONLY',
      'oldAuthorityRevocationSHA256':revocation['authorityEvidenceSHA256'],'plantJournalSHA256':plant_sha,
      'intentSHA256':digest(intent),'utilitySHA256':digest(utility),'commandRetried':False,'ackWritten':False,'permissionRestored':False},selected[0]


def _open_service(target):
    request,_=target.inputs();path=private_path(request['ac01OperatingServiceDirectory'])
    if not path.is_file():raise ValueError('Original service missing; no reseed')
    db=sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=0,isolation_level=None)
    try:DurableStorageStore._configure(db);db.execute('BEGIN IMMEDIATE');return db
    except BaseException:db.close();raise


def prepare(target,*,now_ms=None):
    at=_now() if now_ms is None else now_ms
    if type(at) is not int or at<0:raise ValueError('Trusted local proposal time required')
    with closing(_open_service(target)) as db,ExitStack() as stack:
        facts,_=_snapshot_nominal(stack,db,target)
        return {'kind':'TEST_ONLY_NOMINAL_RECONCILIATION_PROPOSAL',**facts,'nonce':os.urandom(32).hex(),'issuedAtMs':at,'expiresAtMs':at+600000}


def _approval(envelope,proposal,policy,at,openssl):
    if policy.get('kind')!='TEST_ONLY_NOMINAL_RECONCILIATION_REVIEW_POLICY':raise ValueError('Explicit nominal reconciliation reviewer policy required')
    body=envelope.get('payload',{}) if isinstance(envelope,dict) else {}
    fields={'kind','decisionId','reviewerPrincipal','proposalSHA256','decision','rationale','competenceStatement','conflictStatement','issuedAtMs','expiresAtMs'}
    if not isinstance(body,dict) or set(body)!=fields or body['kind']!='TEST_ONLY_ACCOUNTABLE_NOMINAL_DISPOSITION' or body['decision']!=DECISION or body['proposalSHA256']!=digest(proposal):raise ValueError('Exact explicit proposal approval required')
    if str(uuid.UUID(body['decisionId']))!=body['decisionId']:raise ValueError('Unique decision identity required')
    reviewer=policy.get('reviewers',{}).get(body['reviewerPrincipal'])
    if not reviewer or reviewer.get('enabled') is not True or reviewer.get('scope')!=PROFILE:raise ValueError('Reviewer not approved for nominal reconciliation')
    key=Path(reviewer['publicKeyFile']).resolve(strict=True)
    if _sha(key)!=reviewer['publicKeyFileSHA256']:raise ValueError('Reviewer public key pin changed')
    verify_envelope(envelope,key,openssl)
    if any(type(body[k]) is not int for k in ['issuedAtMs','expiresAtMs']) or not proposal['issuedAtMs']<=body['issuedAtMs']<=at<body['expiresAtMs']<=proposal['expiresAtMs']:raise ValueError('Fresh explicit approval required')
    if any(not isinstance(body[k],str) or not 1<=len(body[k])<=2000 for k in ['rationale','competenceStatement','conflictStatement']):raise ValueError('Accountable reviewer rationale/competence/conflicts required')
    return body


def _record(db,scope):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(TABLE,)).fetchone():return None
    row=db.execute('SELECT receipt,receipt_sha,final_events_sha FROM nominal_reconciliation WHERE scope=?',(scope,)).fetchone()
    if not row:return None
    receipt=_json(row[0]);service=db.execute('SELECT stage,events FROM service WHERE scope=? AND contract=?',(scope,contract()[1])).fetchone()
    if digest(receipt)!=row[1] or not service or service[0]!='RETIRED' or digest(_json(service[1]))!=row[2]:raise ValueError('Reconciliation audit/service inconsistency')
    if receipt['proposalSHA256']!=digest(receipt['proposal']) or receipt['decisionSHA256']!=digest(receipt['decision']) or receipt['decision']['payload']['proposalSHA256']!=receipt['proposalSHA256'] or receipt['priorServiceEventsSHA256']!=digest(_json(service[1])[:-1]):raise ValueError('Signed review/proposal/history audit differs')
    if db.execute('SELECT binding,contract FROM service_meta WHERE id=1').fetchone()!=(receipt['evidence']['plantBindingSHA256'],receipt['evidence']['serviceContractSHA256']):raise ValueError('Reconciliation service metadata changed')
    event=_json(service[1])[-1]
    if event!={'event':'ACCOUNTABLE_NOMINAL_RECONCILIATION','receiptSHA256':row[1],'outcome':receipt['outcome']}:raise ValueError('Reconciliation event/audit join differs')
    return receipt


def inspect_reconciliation(target):
    _,saved=target.inputs()
    with closing(_open_service(target)) as db:return _record(db,saved['writerRevision'])


def reconcile(target,proposal,decision,policy,*,openssl,now_ms=None):
    proposal,decision,policy=json.loads(canonical([proposal,decision,policy]));at=_now() if now_ms is None else now_ms
    if type(at) is not int or at<0 or proposal.get('kind')!='TEST_ONLY_NOMINAL_RECONCILIATION_PROPOSAL' or any(type(proposal.get(k)) is not int for k in ['issuedAtMs','expiresAtMs']) or not proposal['issuedAtMs']<=at<proposal['expiresAtMs'] or proposal['expiresAtMs']-proposal['issuedAtMs']!=600000:raise ValueError('Fresh bounded nominal proposal required')
    approved=_approval(decision,proposal,policy,at,openssl);_checkpoint('after_decision')
    with closing(_open_service(target)) as db,ExitStack() as stack:
        _,saved=target.inputs();scope=saved['writerRevision'];old=_record(db,scope)
        if old:
            if old['proposalSHA256']!=digest(proposal) or old['decisionSHA256']!=digest(decision):raise ValueError('Scope already reconciled by a different decision')
            return {'receipt':old,'idempotentReplay':True}
        facts,row=_snapshot_nominal(stack,db,target)
        expected={k:v for k,v in proposal.items() if k not in ['kind','nonce','issuedAtMs','expiresAtMs']}
        if facts!=expected:raise ValueError('Stale or substituted reconciliation evidence')
        _checkpoint('after_evidence')
        receipt={'proposal':proposal,'kind':'TEST_ONLY_ACCOUNTABLY_RECONCILED_NOMINAL_SCOPE','scope':scope,'proposalSHA256':digest(proposal),'decisionSHA256':digest(decision),'decision':decision,
          'outcome':facts['outcome'],'evidence':facts,'priorServiceEventsSHA256':facts['expectedServiceEventsSHA256'],'serviceStage':'RETIRED',
          'commandRetried':False,'ackWritten':False,'plantModified':False,'intentModified':False,'utilityModified':False,'oldAuthorityRestored':False,
          'newOperatingScopeAuthorized':False,'independentReviewClaimed':False,'domainAdmission':False}
        receipt_sha=digest(receipt);events=_json(row[3]);events.append({'event':'ACCOUNTABLE_NOMINAL_RECONCILIATION','receiptSHA256':receipt_sha,'outcome':facts['outcome']})
        db.execute('CREATE TABLE IF NOT EXISTS nominal_reconciliation (scope TEXT PRIMARY KEY, decision_id TEXT UNIQUE NOT NULL, receipt TEXT NOT NULL, receipt_sha TEXT NOT NULL, final_events_sha TEXT NOT NULL)')
        db.execute('INSERT INTO nominal_reconciliation VALUES(?,?,?,?,?)',(scope,approved['decisionId'],canonical(receipt).decode(),receipt_sha,digest(events)));_checkpoint('after_audit_insert')
        changed=db.execute("UPDATE service SET stage='RETIRED',events=? WHERE scope=? AND contract=? AND stage=? AND events=?",(canonical(events).decode(),scope,row[1],row[2],row[3])).rowcount
        if changed!=1:raise ValueError('Original service compare-and-swap refused')
        _checkpoint('after_service_update')
        if not all(_ended(p) for p in [saved['pid'],*saved['workerPids'].values()]):raise ValueError('Original process identity reused; re-review required')
        _checkpoint('before_commit');db.commit();_checkpoint('after_commit')
        verified=_record(db,scope)
        if verified!=receipt:raise ValueError('Durable reconciliation readback differs')
        return {'receipt':verified,'idempotentReplay':False}
