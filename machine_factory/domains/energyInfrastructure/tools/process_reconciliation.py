"""Fresh-process TEST_ONLY durable inspection; never restore a capability or lease."""
from contextlib import closing
import hashlib,json,os,subprocess,sys
from pathlib import Path
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import PINS
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore,encode
from observation_inbox import digest
from writer_authority import WriterAuthority
from known_rollback_recovery import RECOVERY_CASE,RECOVERY_COMMAND

def journal_sha(journal):return hashlib.sha256(encode(journal).encode()).hexdigest()

def revision(scope,identity,authority_id):
    return digest({'inbox':scope['inboxId'],'configuration':scope['configurationSHA256'],
        'certificate':scope['certificateSHA256'],'epoch':scope['epoch'],
        'pins':tuple((p,scope['sourcePins'][p]) for p in PINS),'leaseMs':1000,'authority':authority_id,'enrollment':identity})

def inspect_request(request):
    boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))
    authority=WriterAuthority(Path(request['authorityDirectory']),boot.authority_id)
    actual=[]
    for name in ('old','new'):
        expected=request[name]
        with closing(authority.connect()) as connection:
            row=connection.execute('SELECT scope,digest FROM enrollments WHERE id=?',(expected['enrollmentId'],)).fetchone()
        if row is None or row[1]!=digest(json.loads(row[0])):raise ValueError('Durable enrollment missing or inconsistent')
        scope=json.loads(row[0])
        if revision(scope,expected['enrollmentId'],authority.authority_id)!=expected['writerRevision']:
            raise ValueError('Durable enrollment revision differs from native evidence')
        actual.append(authority.is_active(expected['enrollmentId'],scope))
    old=CommandIntentStore(Path(request['old']['ledgerDirectory']),request['old']['writerRevision'])
    new=CommandIntentStore(Path(request['new']['ledgerDirectory']),request['new']['writerRevision'])
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId']);journal=plant.export()
    if (actual!=[False,True] or old.inspect()!=request['old']['intent'] or new.inspect()!=request['new']['intent']
            or old.inspect()['state']!='PENDING' or new.inspect()['state']!='ACKNOWLEDGED'
            or old.command()['command']['id']!='scoped-ramp-charge' or new.command()['command']['id']!=RECOVERY_COMMAND
            or journal_sha(journal)!=request['journalSHA256'] or len(journal['events'])!=1
            or journal['events'][0]['payload']!=new.command()['command']):
        raise ValueError('Fresh-process durable reconciliation differs')
    return {'result':'PASS','kind':'TEST_ONLY_FRESH_PROCESS_DURABLE_RECONCILIATION','pid':os.getpid(),'parentPid':os.getppid(),
            'oldOwnerActive':actual[0],'newEnrollmentActive':actual[1],'oldIntent':old.inspect(),'newIntent':new.inspect(),
            'journalSHA256':journal_sha(journal),'committedEventCount':1,'capabilityMinted':False,
            'nativeLeaseRestored':False,'nativeAuthorizationPerformed':False,'pendingCommandExecuted':False}

def spawn_inspection(request):
    completed=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--inspect'],input=json.dumps(request),
        capture_output=True,text=True,timeout=30)
    if completed.returncode or len(completed.stdout)>32768:raise ValueError('Fresh-process reconciliation refused: '+completed.stderr[-2000:])
    result=json.loads(completed.stdout)
    if result['result']!='PASS' or result['pid']==os.getpid() or result['parentPid']!=os.getpid():
        raise ValueError('Independent fresh child identity missing')
    return result

def build_request(report,run):
    run=Path(run);recovered=report['cases'][RECOVERY_CASE];proof=recovered['recovery'];origin=proof['originCase']
    boot=run/'bootstrap.json';boot_sha=hashlib.sha256(boot.read_bytes()).hexdigest()
    authority_id=json.loads(boot.read_text())['authorityId'];authority=WriterAuthority(run/'authority',authority_id)
    entries={}
    with closing(authority.connect()) as connection:
        for label,case in [('old',origin),('new',RECOVERY_CASE)]:
            rows=connection.execute('SELECT id,scope FROM enrollments WHERE epoch=?',('joint.'+case,)).fetchall()
            if len(rows)!=1:raise ValueError('Exact native enrollment required for process reconciliation')
            identity,scope=rows[0];scope=json.loads(scope)
            expected=proof['oldWriterRevision' if label=='old' else 'newWriterRevision']
            if revision(scope,identity,authority_id)!=expected:raise ValueError('Native revision/enrollment binding differs')
            entries[label]={'enrollmentId':identity,'writerRevision':expected,'ledgerDirectory':str(run/(case+'-intent')),
                            'intent':proof['oldIntent' if label=='old' else 'newIntent']}
    return {'bootstrapPath':str(boot),'bootstrapSHA256':boot_sha,'authorityDirectory':str(run/'authority'),
            'plantDirectory':str(run/(origin+'-plant')),'runId':recovered['journal']['runId'],
            'journalSHA256':journal_sha(recovered['journal']),**entries}

def run_reconciliation(report,run,work):
    work=Path(work);work.mkdir(mode=0o700);request=build_request(report,run)
    result=spawn_inspection(request)
    if result['journalSHA256']!=request['journalSHA256'] or result['oldIntent']!=request['old']['intent'] or result['newIntent']!=request['new']['intent']:
        raise ValueError('Fresh child receipt differs from native durable evidence')
    # Reopen again in the parent; the child must not alter plant or intent records.
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
    if journal_sha(plant.export())!=request['journalSHA256']:raise ValueError('Process inspection changed plant')
    (work/'request.json').write_text(json.dumps(request,indent=2)+'\n');(work/'child-result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    if sys.argv[1:]!=['--inspect']:raise ValueError('Explicit TEST_ONLY inspection mode required')
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536:raise ValueError('Bounded process inspection request required')
    print(json.dumps(inspect_request(json.loads(raw))))
