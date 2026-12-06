"""TEST_ONLY operating-candidate Source/action lifecycle over actual native PE state.

The service log is separate from plant/intent transactions. An interrupted pending
action requires reconciliation; this module never retries or grants admission.
"""
from contextlib import closing
import hashlib,json,os,sqlite3,time
from durable_storage import ROOT,private_path,DurableStorageStore,encode
from command_intent_store import CommandIntentStore
from native_observation_core import NativeObservationCore
from fenced_storage_adapter import plant_binding


def contract():
    raw=(ROOT/'assets/ac01-operating-service.json').read_bytes();p=json.loads(raw)
    if (p['kind']!='TEST_ONLY_REF01_OPERATING_SERVICE_CANDIDATE' or p['domain']!='energy-infrastructure'
            or p['candidateMachineId']!='ENI_EXT_ObservationQualification' or p['sourceTTLms']!=1000
            or p['maxCommandLifetimeMs']!=1000 or p['controlAction']!='DENY'
            or p['acceptedDomainActivationAllowed'] is not False or p['domainAdmission'] is not False
            or p['activationScope']!='OWNED_ISOLATED_NATIVE_PE_ONLY'
            or p['nativeSourcePrefix']!='energy-infrastructure.REF01.observation.'
            or p['actionImplementation']!='tools/scoped_simulation_command.py'):
        raise ValueError('Explicit isolated operating-service contract required')
    return p,hashlib.sha256(raw).hexdigest()


def create(directory,binding):
    path=private_path(directory,create=True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);os.close(fd)
    with closing(sqlite3.connect(path)) as c:
        DurableStorageStore._configure(c)
        c.execute('CREATE TABLE service (scope TEXT PRIMARY KEY, contract TEXT NOT NULL, stage TEXT NOT NULL, events TEXT NOT NULL)');c.commit()
        c.execute('CREATE TABLE service_meta (id INTEGER PRIMARY KEY CHECK(id=1), binding TEXT NOT NULL, contract TEXT NOT NULL)')
        c.execute('INSERT INTO service_meta VALUES(1,?,?)',(binding,contract()[1]));c.commit()


def inspect(directory):
    path=private_path(directory)
    if not path.is_file():raise ValueError('Operating service missing; no reseed')
    with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True)) as c:
        rows=c.execute('SELECT scope,contract,stage,events FROM service ORDER BY scope').fetchall()
    sha=contract()[1]
    if any(row[1]!=sha for row in rows):raise ValueError('Operating-service contract changed')
    return [{'scope':r[0],'stage':r[2],'events':json.loads(r[3])} for r in rows]


class OperatingServiceSession:
    def __init__(self,directory,core,grant,binding):
        if type(core) is not NativeObservationCore:raise ValueError('Actual native PE core required')
        self.path=private_path(directory);self.core=core;self.grant=grant;self.binding=binding
        self.profile,self.sha=contract();self.scope=grant.revision();self.source_id=self.profile['nativeSourcePrefix']+self.scope[:12]
        source=core.source_state()
        if (not source['registered'] or source['sourceId']!=self.source_id
                or source['source']['ttlMs']!=1000 or source['source']['active'] is not False
                or source['source']['region']!=self.profile['inputRegion']):
            raise ValueError('Actual operating Source provisioning differs')
        with closing(sqlite3.connect(self.path,timeout=0)) as c:
            DurableStorageStore._configure(c)
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT binding,contract FROM service_meta WHERE id=1').fetchone()!=(binding,self.sha):
                raise ValueError('Operating service plant/contract binding differs')
            if c.execute("SELECT COUNT(*) FROM service WHERE stage!='RETIRED'").fetchone()[0]:
                raise ValueError('Existing operating Source/action requires retirement or reconciliation')
            c.execute('INSERT INTO service VALUES(?,?,?,?)',(self.scope,self.sha,'PROVISIONED',encode([{'event':'NATIVE_SOURCE_PROVISIONED','readback':source}])));c.commit()

    def _transition(self,previous,next_stage,event):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=0,isolation_level=None)) as c:
            DurableStorageStore._configure(c);c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT contract,stage,events FROM service WHERE scope=?',(self.scope,)).fetchone()
            if row is None or row[0]!=contract()[1] or row[1]!=previous:raise ValueError('Operating action already consumed or scope changed')
            events=json.loads(row[2]);events.append(event)
            c.execute('UPDATE service SET stage=?,events=? WHERE scope=?',(next_stage,encode(events),self.scope));c.commit()

    def require_active(self):
        source=self.core.source_state()
        if not source['registered'] or source['sourceId']!=self.source_id or source['source']['active'] is not True:
            raise ValueError('Operating Source is not active')
        if not self.grant.durable_active() or time.monotonic()>=self.grant.expires_monotonic:
            raise ValueError('Operating owner lease is not active')
        return source

    def begin(self,profile):
        from ac01_dispatch import _PreparedAC01Dispatch
        if type(profile) is not _PreparedAC01Dispatch or profile.plant_binding!=self.binding:
            raise ValueError('Actual prepared operating action required')
        source=self.require_active();utility=profile.utility_receipt
        if utility['statement']['stateSHA256']!=profile.state_sha256 or utility['statement']['commandId']!=profile.command_id:
            raise ValueError('Operating action utility/source join differs')
        self._transition('PROVISIONED','ACTION_PENDING',{'event':'GOVERNED_ACTION_PENDING',
            'actionId':self.profile['actionId'],'source':source,'command':profile.command(),
            'utilityRequestSHA256':utility['requestSHA256'],'plantBindingSHA256':self.binding})

    def complete(self,profile,plant,ledger):
        if type(plant) is not DurableStorageStore or type(ledger) is not CommandIntentStore:
            raise ValueError('Actual durable operating completion required')
        if ledger.scope!=self.scope or plant_binding(plant)!=self.binding:
            raise ValueError('Operating completion owner/plant scope differs')
        journal=plant.export();intent=ledger.inspect()
        if (intent['state']!='ACKNOWLEDGED' or ledger.command()!= {'plantBindingSHA256':self.binding,'command':profile.command()}
                or journal['events'][-1]['payload']!=profile.command() or not journal['events'][-1]['receipt']['applied']):
            raise ValueError('Operating action completion lacks matching durable ACK/readback')
        self._transition('ACTION_PENDING','ACKNOWLEDGED',{'event':'ACTUAL_ACTION_ACKNOWLEDGED','intent':intent,
            'journalHeadSHA256':journal['headSHA256'],'observation':plant.observe()})

    def retire(self):
        deadline=time.monotonic()+1.5;source=self.core.source_state()
        while source['source']['active'] and time.monotonic()<deadline:
            time.sleep(.02);source=self.core.source_state()
        if source['source']['active'] is not False:raise ValueError('Actual native Source failed TTL expiry')
        expired_attempt=self.core.attempt_simulation()
        if expired_attempt['simulationInvoked']:raise ValueError('Expired operating Source invoked another action')
        retired=self.core.source_state(retire=True)
        if retired['registered']:raise ValueError('Operating Source retirement failed')
        self._transition('ACKNOWLEDGED','RETIRED',{'event':'ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED',
            'expired':source,'expiredNativeAttempt':expired_attempt,'retired':retired})
        return next(x for x in inspect(self.path.parent) if x['scope']==self.scope)
