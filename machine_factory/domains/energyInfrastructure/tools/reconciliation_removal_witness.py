"""Read-only local revocation and same-owner C++ Source-removal witnesses."""
from contextlib import contextmanager,closing
import hashlib,json,os,re,sqlite3,time,uuid,threading
from authenticated_observation_ingress import WriterGrant,source_pins
from native_observation_core import NativeObservationCore
from observation_inbox import digest,encode,milliseconds,now
from operating_service import contract
from process_reconciliation import revision
from writer_authority import location,validate_scope,REASONS


def _uuid(value):
    if not isinstance(value,str) or str(uuid.UUID(value))!=value:raise ValueError('Pinned original authority/enrollment identity required')
    return value


@contextmanager
def revocation_snapshot(directory,authority_id,enrollment_id,scope,writer_revision):
    """Hold a read-only authority snapshot; never call authorize/is_active/tick."""
    _uuid(authority_id);_uuid(enrollment_id);validate_scope(scope);scope=json.loads(encode(scope))
    if scope['sourcePins']!=dict(source_pins()) or revision(scope,enrollment_id,authority_id)!=writer_revision:raise ValueError('Original writer/source-pin join differs')
    path=location(directory)
    if not path.is_file():raise ValueError('Original authority store missing; no reseed')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=0,isolation_level=None)) as db:
        db.execute('PRAGMA trusted_schema=OFF');db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete':raise ValueError('DELETE-mode authority snapshot required')
        meta=db.execute('SELECT id,version,authority,last_seen_ms FROM meta').fetchall();observed=milliseconds(now())
        if len(meta)!=1 or meta[0][:3]!=(1,1,authority_id) or type(meta[0][3]) is not int or not 0<=meta[0][3]<=observed:raise ValueError('Authority identity/schema/clock differs')
        rows=db.execute('SELECT id,certificate,epoch,scope,digest,issued_ms,expires_ms FROM enrollments WHERE id=?',(enrollment_id,)).fetchall()
        if len(rows)!=1:raise ValueError('Original enrollment missing')
        row=rows[0]
        if row[1:5]!=(scope['certificateSHA256'],scope['epoch'],encode(scope),digest(scope)) or any(type(v) is not int for v in row[5:]) or not 0<=row[5]<=meta[0][3] or not 1<=row[6]-row[5]<=3600000:raise ValueError('Enrollment scope/digest/lifetime differs')
        revoked=db.execute('SELECT enrollment,reason,at_ms FROM revocations WHERE enrollment=?',(enrollment_id,)).fetchall()
        blocked=db.execute('SELECT certificate,reason,at_ms FROM blocked_certificates WHERE certificate=?',(scope['certificateSHA256'],)).fetchall()
        for records in [revoked,blocked]:
            if len(records)>1 or any(r[1] not in REASONS or type(r[2]) is not int or not 0<=r[2]<=meta[0][3] for r in records):raise ValueError('Revocation record malformed')
        if revoked and revoked[0][2]<row[5]:raise ValueError('Revocation predates enrollment')
        status='ENROLLMENT_REVOKED' if revoked else 'CERTIFICATE_BLOCKED' if blocked else 'NO_COMMITTED_REVOCATION'
        yield {'kind':'TEST_ONLY_READ_ONLY_REVOCATION_SNAPSHOT','scope':writer_revision,
          'authoritySHA256':hashlib.sha256(authority_id.encode()).hexdigest(),'enrollmentSHA256':hashlib.sha256(enrollment_id.encode()).hexdigest(),
          'enrollmentScopeSHA256':digest(scope),'authorityEvidenceSHA256':digest({'meta':meta,'enrollment':rows,'revocation':revoked,'blocked':blocked}),
          'revocationStatus':status,'terminalRevocationPresent':bool(revoked or blocked),'observedAtMs':observed,
          'clockStatus':'LOCAL_UNQUALIFIED','authorityModified':False,'permissionRestored':False,'controlAction':'DENY'}


def read_revocation(*args):
    with revocation_snapshot(*args) as proof:return proof


class NativeRemovalWitness:
    """Anchor before removal, then inspect the same still-live original core.

    Does not prove a dead owner's cleanup, external inventory, or trusted-owner
    sandboxing. A new/recreated core cannot be supplied to capture().
    """
    def __init__(self,core,grant):
        if type(core) is not NativeObservationCore or type(grant) is not WriterGrant:raise ValueError('Actual original native core and writer grant required')
        if grant.lease_ms!=1000 or (core.epoch,core.revision,core.lease_ms)!=(grant.epoch,grant.revision(),1000):raise ValueError('Original native writer scope differs')
        self._core=core;self._grant=grant;self._pid=os.getpid();self._handle=core._handle;self._source_id=contract()[0]['nativeSourcePrefix']+grant.revision()[:12]
        with core._lock:
            source=core.source_state()
            if source['sourceId']!=self._source_id or source['registered'] is not True or source['source']['active'] is not False:raise ValueError('Original registered inactive Source anchor required')
        self._anchor=digest(source);self._started=time.monotonic_ns();self._used=False;self._capture_lock=threading.Lock()

    def capture(self,authority_directory):
        with self._capture_lock:return self._capture_once(authority_directory)

    def _capture_once(self,authority_directory):
        if self._used:raise ValueError('Removal witness is one-use')
        if os.getpid()!=self._pid or not self._handle or self._core._handle!=self._handle:raise ValueError('Original live core/process required; never recreate')
        g=self._grant
        with revocation_snapshot(authority_directory,g.authority.authority_id,g.enrollment_id,g.scope(),g.revision()) as authority:
            if authority['terminalRevocationPresent'] is not True:raise ValueError('Committed original authority revocation required')
            with self._core._lock:
                before=self._core.source_state();after=self._core.source_state()
                for source in [before,after]:
                    if source['sourceId']!=self._source_id or source['registered'] is not False or source['source'] is not None:raise ValueError('Original native Source removal not observed')
                if before!=after:raise ValueError('Native removal readbacks differ')
            finished=time.monotonic_ns();self._used=True
            result={'kind':'TEST_ONLY_SAME_OWNER_CPP_REMOVAL_WITNESS','pid':self._pid,'scope':g.revision(),
              'sourceIdSHA256':hashlib.sha256(self._source_id.encode()).hexdigest(),'anchorSHA256':self._anchor,
              'startedMonotonicNs':self._started,'finishedMonotonicNs':finished,'authority':authority,
              'nativeReadbackSHA256':digest(before),'sameLiveOwnerCore':True,'nativeSourceRegistered':False,'nativeSourceValueIsNull':True,
              'authoritySnapshotHeldDuringNativeReads':True,'nativeReads':2,'nativeCoverage':'ORIGINAL_OWNER_CPP_CORE_ONLY',
              'externalSourceCoverage':'NOT_ASSESSED','allSourcesRemoved':False,'dispositionAuthorized':False,
              'sourceRemovedByAssessor':False,'authorityModified':False,'commandRetried':False,'serviceRetired':False,
              'permissionRestored':False,'domainAdmission':False,'fullAcceptanceCasesRun':0,'controlAction':'DENY'}
            return validate_witness(result)


def validate_witness(value):
    if value.get('kind')!='TEST_ONLY_SAME_OWNER_CPP_REMOVAL_WITNESS' or value.get('controlAction')!='DENY' or value.get('nativeCoverage')!='ORIGINAL_OWNER_CPP_CORE_ONLY':raise ValueError('Narrow native witness scope required')
    if value.get('externalSourceCoverage')!='NOT_ASSESSED' or value.get('nativeReads')!=2 or value.get('fullAcceptanceCasesRun')!=0:raise ValueError('External/complete-case claims refused')
    for key in ['sameLiveOwnerCore','nativeSourceValueIsNull','authoritySnapshotHeldDuringNativeReads']:
        if value.get(key) is not True:raise ValueError('Missing native witness: '+key)
    for key in ['nativeSourceRegistered','allSourcesRemoved','dispositionAuthorized','sourceRemovedByAssessor','authorityModified','commandRetried','serviceRetired','permissionRestored','domainAdmission']:
        if value.get(key) is not False:raise ValueError('Witness cannot promote '+key)
    authority=value.get('authority',{})
    if authority.get('scope')!=value.get('scope') or authority.get('terminalRevocationPresent') is not True or authority.get('revocationStatus') not in ['ENROLLMENT_REVOKED','CERTIFICATE_BLOCKED'] or authority.get('authorityModified') is not False or authority.get('permissionRestored') is not False:raise ValueError('Terminal original revocation join required')
    if type(value.get('pid')) is not int or value['pid']<=0 or type(value.get('startedMonotonicNs')) is not int or type(value.get('finishedMonotonicNs')) is not int or value['finishedMonotonicNs']<value['startedMonotonicNs']:raise ValueError('Local process/time witness required')
    for key in ['scope','sourceIdSHA256','anchorSHA256','nativeReadbackSHA256']:
        if not isinstance(value.get(key),str) or not re.fullmatch('[0-9a-f]{64}',value[key]):raise ValueError('Witness digest missing')
    return value
