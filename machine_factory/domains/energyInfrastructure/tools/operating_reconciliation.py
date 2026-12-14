"""TEST_ONLY read-only interrupted-service assessment; never ACK, retire or retry."""
from contextlib import ExitStack, closing
import hashlib,json,re,sqlite3
from pathlib import Path
from command_intent_store import digest
from durable_storage import private_path,evaluate,unique_object,MAX_BYTES
from operating_service import contract


def _snapshot(stack,directory,queries):
    path=private_path(directory)
    if not path.is_file():raise ValueError('Existing evidence store required; no reseed')
    db=stack.enter_context(closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=0,isolation_level=None)))
    db.execute('PRAGMA trusted_schema=OFF');db.execute('PRAGMA query_only=ON')
    db.execute('BEGIN')
    if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete':raise ValueError('DELETE-mode evidence stores required')
    rows=[db.execute(query).fetchall() for query in queries]
    return path,rows


def _json(text,limit=MAX_BYTES):
    if not isinstance(text,str) or len(text.encode())>limit:raise ValueError('Evidence size bound exceeded')
    return json.loads(text,object_pairs_hook=unique_object,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Nonfinite evidence')))


def assess(service_directory,intent_directory,plant_directory,scope,run_id):
    """Capture local DELETE-mode read transactions; output is never an authorization.

    Shared read locks remain held through reconstruction. This does not lock native
    Sources or authority stores, authenticate owner-private data, or establish a
    distributed transaction. Missing/changed evidence raises rather than reseeding.
    """
    if not isinstance(scope,str) or not re.fullmatch('[0-9a-f]{64}',scope):raise ValueError('Explicit original writer scope required')
    if not isinstance(run_id,str) or not re.fullmatch('[a-zA-Z0-9_.-]{1,80}',run_id):raise ValueError('Explicit simulator run identity required')
    with ExitStack() as stack:
        _,service=_snapshot(stack,service_directory,['SELECT id,binding,contract FROM service_meta','SELECT scope,contract,stage,events FROM service ORDER BY scope'])
        _,intent=_snapshot(stack,intent_directory,['SELECT id,value FROM scope','SELECT id,command,command_sha,state,receipt,receipt_sha FROM intent'])
        plant_path,plant=_snapshot(stack,plant_directory,['SELECT id,payload,digest FROM journal'])
        binding=digest({'privateStorePath':str(plant_path.resolve()),'runId':run_id})
        profile,contract_sha=contract()
        if service[0]!=[(1,binding,contract_sha)]:raise ValueError('Service plant/contract binding differs')
        selected=[r for r in service[1] if r[0]==scope]
        if len(selected)!=1 or any(r[1]!=contract_sha for r in service[1]):raise ValueError('Original service scope/contract differs')
        _,_,stage,event_text=selected[0];events=_json(event_text)
        names={'PROVISIONED':['NATIVE_SOURCE_PROVISIONED'],'ACTION_PENDING':['NATIVE_SOURCE_PROVISIONED','GOVERNED_ACTION_PENDING'],
               'ACKNOWLEDGED':['NATIVE_SOURCE_PROVISIONED','GOVERNED_ACTION_PENDING','ACTUAL_ACTION_ACKNOWLEDGED']}
        if stage not in names or not isinstance(events,list) or [e.get('event') for e in events]!=names[stage]:raise ValueError('Unfinished service event sequence required')
        if intent[0]!=[(1,scope)] or len(intent[1])>1:raise ValueError('Original intent scope/count differs')
        if len(plant[0])!=1 or plant[0][0][0]!=1:raise ValueError('Exactly one plant journal required')
        _,text,sha=plant[0][0]
        if not isinstance(text,str) or hashlib.sha256(text.encode()).hexdigest()!=sha:raise ValueError('Plant journal digest differs')
        journal=_json(text);restored=evaluate(run_id,'OBSERVE',journal)
        if restored['journal']!=journal:raise ValueError('Plant reconstruction changed evidence')
        observation=restored['result'];record=None;state=None;receipt=None;match=None
        if intent[1]:
            slot,cmd_text,cmd_sha,state,receipt_text,receipt_sha=intent[1][0];record=_json(cmd_text,2048)
            if slot!=1 or digest(record)!=cmd_sha or state not in ['PENDING','ACKNOWLEDGED']:raise ValueError('Intent state/digest differs')
            if not isinstance(record,dict) or set(record)!={'plantBindingSHA256','command'} or record['plantBindingSHA256']!=binding:raise ValueError('Intent plant binding differs')
            command=record['command']
            if not isinstance(command,dict) or set(command)!={'id','storagePowerKw','expectedStateSHA256'}:raise ValueError('Explicit state-bound command required')
            if stage=='PROVISIONED' or events[1]['command']!=command or events[1]['plantBindingSHA256']!=binding or events[1]['actionId']!=profile['actionId']:raise ValueError('Service action/command join differs')
            source=events[0]['readback'];active=events[1]['source'];expected_source=profile['nativeSourcePrefix']+scope[:12]
            if source['sourceId']!=expected_source or active['sourceId']!=expected_source or source['registered'] is not True or active['registered'] is not True or source['source']['active'] is not False or active['source']['active'] is not True:raise ValueError('Historical service Source join differs')
            candidates=[e for e in journal['events'] if e['operation']=='STEP' and e['payload']['id']==command['id']]
            if len(candidates)>1 or any(e['payload']!=command for e in candidates):raise ValueError('Ambiguous/conflicting command journal identity')
            if candidates:
                candidate=candidates[0];r=candidate['receipt']
                if r['applied'] is True and r['replayed'] is False and r['stateBinding']['matched'] is True:match=candidate
            if state=='PENDING':
                if receipt_text is not None or receipt_sha is not None or stage=='ACKNOWLEDGED':raise ValueError('PENDING intent cannot supply an ACK')
            else:
                receipt=_json(receipt_text,65536)
                if digest(receipt)!=receipt_sha or match is None:raise ValueError('ACK lacks matching durable completion')
                if journal['events'][-1]!=match:raise ValueError('ACK current-head qualification requires review of later events')
                if receipt!={'beforeStateSHA256':command['expectedStateSHA256'],'receipt':match['receipt'],'after':observation}:raise ValueError('ACK receipt/readback join differs')
                if stage=='ACKNOWLEDGED' and events[2]!={'event':'ACTUAL_ACTION_ACKNOWLEDGED','intent':{'commandSHA256':cmd_sha,'state':state,'receiptSHA256':receipt_sha},'journalHeadSHA256':journal['headSHA256'],'observation':observation}:raise ValueError('Service ACK/intent/journal/readback join differs')
        elif stage=='ACKNOWLEDGED':raise ValueError('Service ACK without intent')
        classification=('EMPTY_INTENT_UNRESOLVED' if state is None else
          'PENDING_MATCHING_COMPLETION_NO_ACK' if state=='PENDING' and match else
          'PENDING_NO_MATCHING_COMPLETION' if state=='PENDING' else
          'ACK_MATCHING_COMPLETION_SERVICE_PENDING' if stage=='ACTION_PENDING' else 'ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED')
        evidence={'service':service,'intent':intent,'plant':plant}
        return {'kind':'TEST_ONLY_INTERRUPTED_SERVICE_ASSESSMENT','classification':classification,
          'scope':scope,'contractSHA256':contract_sha,'serviceStage':stage,'intentState':state,
          'commandSHA256':None if record is None else digest(record),'matchedEventSHA256':None if match is None else match['eventSHA256'],
          'journalHeadSHA256':journal['headSHA256'],'capturedEvidenceSHA256':digest(evidence),
          'sourceRemovalStatus':'NOT_ASSESSED','authorityStatus':'NOT_ASSESSED','accountableReviewStatus':'PENDING',
          'serviceScopeStillBlocked':True,'commandRetried':False,'ackWritten':False,'serviceRetired':False,
          'permissionRestored':False,'operationalAuthorizationIssued':False,'domainAdmission':False,
          'fullAcceptanceCasesRun':0,'controlAction':'DENY'}


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['service-directory','intent-directory','plant-directory','scope','run-id']:p.add_argument('--'+name,required=True)
    args=p.parse_args();print(json.dumps(assess(**vars(args)),indent=2));raise SystemExit(2)
