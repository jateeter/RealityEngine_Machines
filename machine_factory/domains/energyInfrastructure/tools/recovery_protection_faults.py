"""TEST_ONLY recovery negatives: actual signed mTLS reads and held SQL rollback.

One separately refused lineage is reused only after exact unchanged readback and
explicit retirement. The genuine electrical trip is LAST; no command follows it.
"""
from copy import deepcopy
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from command_intent_store import CommandIntentStore
from continuation_refusals import CASES as REFUSALS,run_refusals,assert_pending_prefix
from durable_storage import DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from process_reconciliation import journal_sha,revision
from run_sunspec_peer_probe import module,environment
from scoped_simulation_command import ScopedSimulationCommand
from signed_protection_source import SignedProtectionSource
from simulator_evidence import sign
from writer_authority import WriterAuthority

CASES=('tampered-signature','replayed-sample','stale-timestamp','incorrect-state-binding','signed-late-fault')
ERRORS={CASES[0]:'Simulator signature operation failed',CASES[1]:'Sensor replay, clock regression or stale evidence',
    CASES[2]:'Sensor replay, clock regression or stale evidence',CASES[3]:'Prepared source or authority refused before commit',
    CASES[4]:'Prepared source or authority refused before commit'}

class Fault:
    """Deliberate simulator fault; consumer receives the unchanged wire evidence."""
    def __init__(self,case):
        if case not in CASES:raise ValueError('Explicit recovery protection fault required')
        self.case=case;self.sent=[];self.received=[]

    def produce(self,statement,key):
        s=deepcopy(statement)
        if s['sequence']==2:
            if self.case==CASES[1]:evidence=deepcopy(self.sent[0])
            else:
                if self.case==CASES[2]:s['sample']['observedAtMs']-=3000
                if self.case==CASES[3]:s['sample']['stateSHA256']='0'*64
                if self.case==CASES[4]:s['sample']['frequencyHz']='61'
                evidence=sign(s,key)
                if self.case==CASES[0]:evidence['statement']['sample']['voltageV']='240'
        elif s['sequence']==1:evidence=sign(s,key)
        else:raise ValueError('Fault fixture exceeded two sensor reads')
        self.sent.append(deepcopy(evidence));return evidence

    def verify_diagnostic(self,snapshot,evidence):
        sample=deepcopy(evidence['statement']['sample'])
        if self.case==CASES[3] and len(self.received)==1:
            # Diagnostic-only normalization permits the RAW signed mismatch to
            # reach the independent relay. Never change received evidence.
            if sample['stateSHA256']!='0'*64:raise ValueError('Wrong-state fault not present')
            sample['stateSHA256']=snapshot.body['stateSHA256']
        snapshot.verify_protection(sample);self.received.append(deepcopy(evidence))


def validate_fault(proof):
    case=proof['case'];expected_sequence=2 if case in CASES[3:] else 1
    results=proof['protectionResults'];trip=case==CASES[-1]
    if (case not in CASES or proof['error']!=ERRORS[case] or proof['commandDeadlineExpired'] or proof['grantExpired']
            or not proof['ownerActiveAtRefusal'] or proof['adapterCalls']!=1 or proof['sensorReads']!=2
            or proof['sourceReadback']['sequence']!=expected_sequence or proof['beforeJournalSHA256']!=proof['afterJournalSHA256']
            or proof['oldIntent']['state']!='PENDING' or proof['newIntent']['state']!='PENDING'
            or proof['command']['id']!='scoped-protection-recovery-'+case
            or [e['event'] for e in proof['transactionAudit']]!=['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK']
            or not proof['transactionAudit'][1]['transactionReadbackMatched'] or len(proof['nativeAudit'])!=4
            or any(e['result']!='AGREES' or e['followersVote'] is not False for e in proof['nativeAudit'])
            or len(proof['nativeTrace'])!=20 or len(results)!=(2 if expected_sequence==2 else 1)
            or not results[0]['allowSimulatedDispatch'] or (expected_sequence==2 and results[-1]['allowSimulatedDispatch'])
            or proof['relayReadback']['tripLatched']!=trip or proof['relayReadback']['position']!=('OPEN' if trip else 'CLOSED')
            or proof['relayReadback']['tripReasons']!=(['FREQUENCY_OUT_OF_RANGE'] if trip else [])
            or proof['sentEvidence']!=proof['receivedEvidence'] or len(proof['receivedEvidence'])!=2
            or len(proof['protectionTransports'])!=2 or proof['gatewayReplay']!='REFUSED'):
        raise ValueError('Recovery protection fault missed actual signed held-candidate rollback')
    first,second=[e['statement'] for e in proof['receivedEvidence']]
    if (first['sequence']!=1 or first['sample']['stateSHA256']!=proof['command']['expectedStateSHA256']
            or (case!=CASES[1] and second['sequence']!=2)
            or (case==CASES[0] and second['sample']['voltageV']!='240')
            or (case==CASES[2] and first['sample']['observedAtMs']-second['sample']['observedAtMs']<=2000)
            or (case==CASES[3] and second['sample']['stateSHA256']!='0'*64)
            or (case==CASES[4] and second['sample']['frequencyHz']!='61')):
        raise ValueError('Declared fault differs from raw signed wire evidence')
    if case==CASES[3] and 'SENSOR_STATE_BINDING_MISMATCH' not in results[-1]['reasons']:
        raise ValueError('Independent relay did not refuse state binding')
    if case==CASES[1] and proof['receivedEvidence'][0]!=proof['receivedEvidence'][1]:
        raise ValueError('Replay case did not reuse exact signed evidence')


def finish_fault(plan,core,grant,request,context):
    adapter=plan['adapter'];ledger=plan['ledger'];plant=adapter.store;origin=plan['recoveryOrigin']
    gate=ScopedSimulationCommand(core,grant,plan['profile'].state_sha256,intent_store=ledger,
        persistent_adapter=adapter,command_profile=plan['profile'])
    try:gate.execute(gate.capability())
    except ValueError as error:
        failure={'error':str(error),'commandDeadlineExpired':time.monotonic()>=gate._deadline,
            'grantExpired':time.monotonic()>=grant.expires_monotonic}
    else:raise ValueError('Faulted recovery committed')
    try:gate.execute(gate.capability())
    except ValueError as error:
        if str(error)!='Command capability already consumed':raise
    else:raise ValueError('Faulted recovery gateway replayed')
    old=CommandIntentStore(Path(origin['ledgerDirectory']),origin['writerRevision'])
    assert_pending_prefix(plant,ledger,plan['before'],gate._intent_record())
    if old.inspect()!=origin['intent']:raise ValueError('Fault changed original pending intent')
    proof={'result':'REFUSED','case':request['protectionFault'],**failure,'ownerActiveAtRefusal':grant.durable_active(),
        'command':plan['profile'].command(),'oldIntent':old.inspect(),'newIntent':ledger.inspect(),
        'adapterCalls':gate.adapter_calls,'sensorReads':plan['sequence'][0],'sourceReadback':plan['source'].inspect(),
        'relayReadback':adapter.relay.snapshot(),'protectionResults':adapter.protection_results,
        'protectionTransports':plan['transports'],'sentEvidence':plan['fault'].sent,'receivedEvidence':plan['fault'].received,
        'nativeAudit':core.audit,'nativeTrace':context['trace'],'transactionAudit':adapter.transaction_audit,
        'beforeJournalSHA256':journal_sha(plan['before']),'afterJournalSHA256':journal_sha(plant.export()),
        'gatewayReplay':'REFUSED','capabilityMinted':True,'commandDispatched':False,'followersVote':False}
    (plan['work']/'raw-fault-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
    validate_fault(proof);return proof


def inspect_fault(request):
    owner=request['owner'];proof=owner['continuation'];validate_fault(proof)
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);before=plant.export()
    authority=WriterAuthority(Path(request['authorityDirectory']),request['authorityId'])
    for entry in request['pendingOwners']:
        if (authority.is_active(entry['enrollmentId'],entry['scope'])
                or revision(entry['scope'],entry['enrollmentId'],authority.authority_id)!=entry['writerRevision']
                or CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']
                or entry['intent']['state']!='PENDING'):
            raise ValueError('Retired pending owner changed')
    ledger=CommandIntentStore(Path(owner['ledgerDirectory']),owner['writerRevision'])
    assert_pending_prefix(plant,ledger,before,{'plantBindingSHA256':plant_binding(plant),'command':proof['command']})
    sensor=SignedProtectionSource(Path(owner['ledgerDirectory']).parent/'source',request['sensorPin'],plant_binding(plant),owner['scope']['epoch'])
    relay=DurableProtection(Path(owner['ledgerDirectory']).parent/'relay',plant_binding(plant))
    if (journal_sha(before)!=proof['beforeJournalSHA256'] or sensor.inspect()!=proof['sourceReadback']
            or relay.snapshot()!=proof['relayReadback'] or plant.export()!=before):
        raise ValueError('Reopened plant/source/relay differs')
    return {'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'pendingOwnersPreserved':len(request['pendingOwners']),
        'journalSHA256':journal_sha(before),'events':1,'relayReadback':relay.snapshot(),'sourceReadback':sensor.inspect(),
        'pendingCommandRetried':False,'acknowledgementWritten':False,'nativeLeaseRestored':False,'capabilityMinted':False}


def run_faults(report,run,work,commands,args):
    from restarted_owner_qualification import spawn_owner
    from restarted_continuation import accounting
    from run_sunspec_peer_probe import pin
    run,work=Path(run),Path(work);work.mkdir(mode=0o700)
    origin_case=REFUSALS[0]
    refusal=run_refusals(report,run,work/'origin',commands,args,selected_cases=(origin_case,),namespace="protection")
    origin=json.loads((work/'origin'/origin_case/'owner/result.json').read_text())
    plant=DurableStorageStore(work/'origin'/origin_case/'plant',origin['snapshot']['runId']);before=plant.export()
    boot=run/'bootstrap.json';authority=WriterAuthority(run/'authority',json.loads(boot.read_text())['authorityId'])
    pki=module('protection_fault_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('protection_fault_tls',args.localai_root/'services/api/core/lane_tls.py')
    pending=[origin];cases={};seen_ids={origin['continuation']['record']['command']['id']}
    with environment({'RE_PKI_DIR':str(run/'pki')}):
        pki.issue('protection-fault-collector','client',[],[],None);pki.issue('protection-fault-sensor','server',[],['127.0.0.1'],None)
        for case in CASES:
            # Verify real durable records before minting another scope. Historical
            # proof alone is insufficient to justify a fresh negative attempt.
            if plant.export()!=before:raise ValueError('Recovery plant changed before next fault')
            for prior in pending:
                intent=CommandIntentStore(Path(prior['ledgerDirectory']),prior['writerRevision'])
                if (authority.is_active(prior['enrollmentId'],prior['scope'])
                        or intent.inspect()!=prior['intent'] or intent.inspect()['state']!='PENDING'
                        or DurableProtection(Path(prior['ledgerDirectory']).parent/'relay',plant_binding(plant)).snapshot()['tripLatched']):
                    raise ValueError('Never recover with changed pending origin, active owner or trip')
            request={'directory':str(work/case),'plantDirectory':str(plant.path.parent),'runId':plant.run_id,
                'journalSHA256':journal_sha(before),'stateSHA256':plant.state_token()['expectedStateSHA256'],
                'bootstrapPath':str(boot),'bootstrapSHA256':hashlib.sha256(boot.read_bytes()).hexdigest(),
                'authorityDirectory':str(run/'authority'),'pkiDirectory':str(run/'pki'),'commands':commands,
                'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),'localaiRoot':str(args.localai_root),
                'epoch':'protection.recovery.'+case,'die':False,'continuationStage':'protection-fault','protectionFault':case,'recoveryOrigin':origin}
            fresh=spawn_owner(request);proof=fresh['continuation'];validate_fault(proof)
            if (plant.export()!=before or proof['command']['id'] in seen_ids
                    or any(fresh['writerRevision']==e['writerRevision'] or fresh['scope']['inboxId']==e['scope']['inboxId']
                        or fresh['scope']['epoch']==e['scope']['epoch'] for e in pending)):
                raise ValueError('Fault recovery reused pending scope or changed plant')
            seen_ids.add(proof['command']['id']);authority.revoke(fresh['enrollmentId']);pending.append(fresh)
            inspection={'owner':fresh,'pendingOwners':[{k:e[k] for k in ('ledgerDirectory','writerRevision','intent','enrollmentId','scope')} for e in pending],
                'plantDirectory':str(plant.path.parent),'runId':plant.run_id,'authorityDirectory':str(run/'authority'),
                'authorityId':authority.authority_id,'sensorPin':pin(pki.paths('protection-fault-sensor')['cert'])}
            child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(inspection),capture_output=True,text=True,timeout=30)
            if child.returncode:raise ValueError('Fresh protection recovery inspection failed: '+child.stderr[-1500:])
            inspected=json.loads(child.stdout)
            if inspected['pid'] in (os.getpid(),fresh['pid']) or inspected['parentPid']!=os.getpid():raise ValueError('Fresh inspector identity missing')
            allocated=accounting(before,pki,tls,steps=1,collector_name='protection-fault-collector')
            if plant.export()!=before:raise ValueError('Read-only fault accounting changed plant')
            cases[case]={'result':'PASS','refusal':proof,'freshProcessReconciliation':inspected,'accounting':allocated}
            (work/case/'fault-report.json').write_text(json.dumps(cases[case],indent=2)+'\n')
    result={'result':'PASS','kind':'TEST_ONLY_FIVE_RECOVERY_PROTECTION_FAULTS','origin':refusal,'cases':cases,
        'sameRefusedPlant':True,'tripExecutedLast':True,'commandsAfterTrip':0,'pendingCommandRetried':False,
        'domainAdmission':False,'deployedQuorumQualified':False,'followersVote':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit protection recovery inspection mode required')
    raw=sys.stdin.buffer.read(262145)
    if len(raw)>262144:raise ValueError('Inspection request exceeds bound')
    print(json.dumps(inspect_fault(json.loads(raw))))
