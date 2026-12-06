"""Durable TEST_ONLY collector receipts; never device-truth or native Source authority.

Only poll() inserts readings, from an authenticated read_block() call. Consumers
name stored sequence IDs rather than submitting their own transport claims.
SQLite protects local commit/restart boundaries, not owner rollback or tampering.
"""
from contextlib import closing
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import uuid
from sunspec_tls_peer import read_block,SUITES
ROOT=Path(__file__).resolve().parents[1]
PINS=['assets/bedes-electrical-binding.json','assets/electrical-meter-reading.schema.json','assets/bedes-electrical-observations.schema.json','assets/function-bindings/generic.json','assets/bedes-attribute-map.json','assets/source-receipt.json','intake/public-models/sunspec/model_203.json','tools/project_bedes_electrical.mjs','tools/projection_tls.py','tools/projection_worker.mjs','tools/observation_inbox.py','tools/sunspec_tls_peer.py','tools/simulator_evidence.py','tools/screen_observation_oracle.py','tools/build_observation_oracle.py','assets/independent-observation-oracle.json','tools/build_observation_sources.py','tools/draft_observation_sources.py','assets/observation-source-bindings.json','identity-decision.json','tools/build_observation_candidate.py','candidate-machines/ENI_EXT_ObservationQualification.json']

def encode(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def digest(value):return hashlib.sha256(encode(value).encode()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def milliseconds(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z',value):raise ValueError('Expected collector UTC milliseconds')
    d=datetime.strptime(value,'%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc);return int(d.timestamp()*1000)
def path_for(directory,create=False):
    directory=Path(directory)
    if directory.is_symlink():raise ValueError('Inbox directory cannot be a symlink')
    if create:directory.mkdir(mode=0o700,parents=False,exist_ok=True)
    directory=directory.resolve(strict=True);s=directory.stat()
    if directory.is_relative_to(ROOT) or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError('Inbox requires private external user-owned directory')
    path=directory/'observations.sqlite3'
    if path.exists() or path.is_symlink():
        s=path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError('Inbox requires private regular database')
    return path

def configuration(server_pin,max_age_ms=2000,*,simulator_epoch=None,reading_profile="DEFAULT"):
    if not isinstance(server_pin,str) or not re.fullmatch('[0-9a-f]{64}',server_pin) or type(max_age_ms) is not int or not 1<=max_age_ms<=3600000:raise ValueError('Invalid inbox peer pin/freshness policy')
    if simulator_epoch is not None and (not isinstance(simulator_epoch,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}',simulator_epoch)):raise ValueError('Invalid configured simulator epoch')
    from projection_tls import scope
    projection_scope=scope()
    if reading_profile not in {'DEFAULT','REF01_STORAGE','REF01_COUPLED'}:
        raise ValueError('Unknown configured reading profile')
    template=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())
    extra=[]
    if reading_profile in {'REF01_STORAGE','REF01_COUPLED'}:
        path='assets/storage-device-opening-meter-interval.json'
        interval=json.loads((ROOT/path).read_text())
        template={**interval,'sourceIdentity':interval['end']['sourceIdentity']}
        extra=[path,'assets/function-bindings/ref01_connected.json']
        if reading_profile=='REF01_COUPLED':extra+=['assets/coupled-observation-oracle.json','tools/build_coupled_observation_oracle.py','assets/ac01-electrical-profile.json']
    keys=['sourceProjection','sourceProjectionSHA256','meterAssetId','boundaryId','modelId','sourceIdentity']
    return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_COLLECTOR_CONFIGURATION','serverCertificateSHA256':server_pin,'maxAgeMs':max_age_ms,'readingContext':{k:template[k] for k in keys},'simulatorEpoch':simulator_epoch,'projectionScope':projection_scope,
        **({} if reading_profile=='DEFAULT' else {'readingProfile':reading_profile}),
        'sourcePins':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in [*PINS,*extra]},'timeBasis':'COLLECTOR_RECEIPT_NOT_DEVICE_OBSERVATION','clockConfidence':'LOCAL_UNQUALIFIED','simulationOnly':True,'controlAction':'DENY'}

def validate_config(config):
    if not isinstance(config,dict) or len(encode(config))>16384:raise ValueError('Invalid inbox configuration')
    if config!=configuration(config.get('serverCertificateSHA256'),config.get('maxAgeMs'),simulator_epoch=config.get('simulatorEpoch'),reading_profile=config.get('readingProfile','DEFAULT')):raise ValueError('Inbox configuration/source drift')

def project(reading):
    from projection_tls import project as secure_project
    return secure_project(reading)

class ObservationInbox:
    LIMIT=100
    def __init__(self,directory,config):
        validate_config(config);self.path=path_for(directory);self.config=json.loads(encode(config));self.config_digest=digest(config)
        if not self.path.is_file():raise ValueError('Inbox missing; explicit create required')
        self.inspect()
    @classmethod
    def create(cls,directory,config):
        validate_config(config);path=path_for(directory,True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);os.close(fd)
        with closing(sqlite3.connect(path,isolation_level=None,timeout=0)) as c:
            cls.configure(c);c.execute('BEGIN IMMEDIATE')
            c.execute('CREATE TABLE metadata (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL, consumed INTEGER NOT NULL, evaluation TEXT, inbox TEXT NOT NULL)')
            c.execute('CREATE TABLE receipts (sequence INTEGER PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL)')
            c.execute('CREATE TABLE native_deliveries (sequence INTEGER PRIMARY KEY REFERENCES receipts(sequence), revision TEXT NOT NULL, status TEXT NOT NULL)')
            c.execute('CREATE TABLE simulator_evidence (local_sequence INTEGER PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL)')
            c.execute('INSERT INTO metadata VALUES(1,?,0,NULL,?)',(encode(config),str(uuid.uuid4())));c.commit()
        return cls(directory,config)
    @staticmethod
    def configure(c):
        c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL')
    def connect(self):
        # Recheck private files and source/configuration before every use.
        validate_config(self.config);path_for(self.path.parent)
        if not self.path.is_file():raise ValueError('Inbox database missing')
        c=sqlite3.connect(self.path,isolation_level=None,timeout=0)
        try:self.configure(c)
        except BaseException:
            c.close();raise
        return c
    def state(self,c):
        meta=c.execute('SELECT config,consumed,evaluation,inbox FROM metadata WHERE id=1').fetchone()
        if not meta or meta[0]!=encode(self.config):raise ValueError('Stored inbox configuration mismatch')
        if not isinstance(meta[3],str) or str(uuid.UUID(meta[3]))!=meta[3]:raise ValueError('Invalid inbox identity')
        rows=c.execute('SELECT sequence,body,digest FROM receipts ORDER BY sequence').fetchall()
        if len(rows)>self.LIMIT or not 0<=meta[1]<=len(rows):raise ValueError('Invalid inbox watermark/count')
        previous=None
        for expected,(sequence,body,sha) in enumerate(rows,1):
            if sequence!=expected:raise ValueError('Inbox sequence discontinuity')
            value=json.loads(body)
            if encode(value)!=body or digest(value)!=sha or type(value['sequence']) is not int or value['sequence']!=sequence or value['configurationSHA256']!=self.config_digest or value['inboxId']!=meta[3]:raise ValueError('Inbox receipt consistency mismatch')
            if previous is not None and milliseconds(value['acquiredAt'])<previous:raise ValueError('Inbox acquisition clock regressed')
            r=value['readback'];t=r['transport']
            if set(value)!={'sequence','inboxId','configurationSHA256','acquiredAt','readback'} or set(r)!={'blockHex','transport','transactionId','unitId','startAddress','registerCount','simulationOnly','controlAction'} or set(t)!={'tlsVersion','cipher','group','peerCertificateSHA256'}:raise ValueError('Unexpected stored receipt fields')
            if t['peerCertificateSHA256']!=self.config['serverCertificateSHA256'] or t['tlsVersion']!='TLSv1.3' or t['cipher'] not in SUITES or t['group'] not in {'X25519MLKEM768','X25519','secp384r1'} or r['transactionId']!=sequence or r['unitId']!=1 or r['startAddress']!=0 or r['registerCount']!=107 or r['simulationOnly'] is not True or r['controlAction']!='DENY':raise ValueError('Stored peer/configuration binding mismatch')
            if not isinstance(r['blockHex'],str) or not re.fullmatch('[0-9a-fA-F]{428}',r['blockHex']) or bytes.fromhex(r['blockHex'])[:4]!=bytes.fromhex('00cb0069'):raise ValueError('Stored SunSpec readback malformed')
            previous=milliseconds(value['acquiredAt'])
        if meta[2] is not None:milliseconds(meta[2])
        proofs=c.execute('SELECT local_sequence,body,digest FROM simulator_evidence ORDER BY local_sequence').fetchall()
        if self.config['simulatorEpoch'] is None and proofs:raise ValueError('Simulator evidence in disabled inbox')
        if self.config['simulatorEpoch'] is not None:
            if len(proofs)!=meta[1]:raise ValueError('Simulator evidence/watermark mismatch')
            for expected,(local_sequence,body,sha) in enumerate(proofs,1):
                value=json.loads(body);statement=value['evidence']['statement']
                if local_sequence!=expected or encode(value)!=body or digest(value)!=sha or statement['sequence']!=expected or statement['epoch']!=self.config['simulatorEpoch'] or statement['configurationSHA256']!=self.config_digest:raise ValueError('Stored simulator evidence discontinuity')
        return rows,meta[1],meta[2],meta[3]
    def inspect(self):
        with closing(self.connect()) as c:
            c.execute('BEGIN');rows,consumed,evaluation,inbox_id=self.state(c)
            return {'inboxId':inbox_id,'acquired':len(rows),'consumed':consumed,'configurationSHA256':self.config_digest,'lastEvaluationAt':evaluation}
    def poll(self,port,context):
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');rows,consumed,evaluation,inbox_id=self.state(c)
            if len(rows)>=self.LIMIT:raise ValueError('Inbox full; no network call')
            result=read_block(port,context,self.config['serverCertificateSHA256'],transaction=len(rows)+1)
            acquired=now();milliseconds(acquired)
            if rows and milliseconds(acquired)<milliseconds(json.loads(rows[-1][1])['acquiredAt']):raise ValueError('Collector acquisition clock regressed')
            body={'sequence':len(rows)+1,'inboxId':inbox_id,'configurationSHA256':self.config_digest,'acquiredAt':acquired,'readback':result}
            c.execute('INSERT INTO receipts VALUES(?,?,?)',(body['sequence'],encode(body),digest(body)));self.state(c);c.commit()
            return {'sequence':body['sequence'],'inboxId':inbox_id,'receiptSHA256':digest(body),'configurationSHA256':self.config_digest,'controlAction':'DENY'}
    def receipt(self,sequence):
        if type(sequence) is not int or sequence<1:raise ValueError('Invalid inbox sequence')
        with closing(self.connect()) as c:
            c.execute('BEGIN');rows,_,_,_=self.state(c)
            if sequence>len(rows):raise ValueError('Missing collector receipt')
            return json.loads(rows[sequence-1][1])
    def consume(self,sequence):
        if self.config['simulatorEpoch'] is not None:raise ValueError('Configured simulator requires signed evidence')
        return self._consume(sequence)
    def consume_simulated(self,sequence,evidence,certificate):
        if self.config['simulatorEpoch'] is None:raise ValueError('Signed simulator mode is not configured')
        return self._consume(sequence,evidence,certificate)
    def _consume(self,sequence,evidence=None,certificate=None):
        if type(sequence) is not int or sequence<1:raise ValueError('Invalid inbox sequence')
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');rows,consumed,previous_eval,inbox_id=self.state(c)
            if sequence!=consumed+1 or sequence>len(rows):raise ValueError('Replayed, out-of-order or missing collector receipt')
            body=json.loads(rows[sequence-1][1]);evaluation=now();milliseconds(evaluation)
            if milliseconds(evaluation)<milliseconds(body['acquiredAt']) or (previous_eval and milliseconds(evaluation)<milliseconds(previous_eval)):raise ValueError('Collector evaluation clock regressed')
            reading={**self.config['readingContext'],'schemaVersion':'1.0.0','kind':'SYNTHETIC_ELECTRICAL_METER_READING','observedAt':body['acquiredAt'],'receivedAt':body['acquiredAt'],'evaluationAt':evaluation,
                'maxAgeMs':self.config['maxAgeMs'],'quality':'UNKNOWN','blockHex':body['readback']['blockHex'],'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}
            statement=None
            if self.config['simulatorEpoch'] is not None:
                from simulator_evidence import verify
                previous=c.execute('SELECT body FROM simulator_evidence ORDER BY local_sequence DESC LIMIT 1').fetchone()
                last=json.loads(previous[0])['evidence']['statement'] if previous else None
                statement=verify(evidence,certificate,self.config,self.config_digest,body['readback']['blockHex'],body['acquiredAt'],evaluation,last['sequence'] if last else 0,last['observedAt'] if last else None)
                reading['observedAt']=statement['observedAt'];reading['quality']=statement['quality']
            # A valid authenticated transport cannot promote unqualified sensor quality to GOOD.
            observations=project(reading)
            from screen_observation_oracle import screen
            observations,plausibility=screen(observations,reading_profile=self.config.get('readingProfile','DEFAULT'))
            from draft_observation_sources import draft
            native_draft=draft(observations,statement is not None,plausibility,reading_profile=self.config.get('readingProfile','DEFAULT'))
            if statement is not None:
                proof={'evidence':evidence,'certificate':certificate,'plausibility':plausibility,'nativeSourceDraft':native_draft};c.execute('INSERT INTO simulator_evidence VALUES(?,?,?)',(sequence,encode(proof),digest(proof)))
            c.execute('UPDATE metadata SET consumed=?,evaluation=? WHERE id=1',(sequence,evaluation));c.commit()
            return {'sequence':sequence,'inboxId':inbox_id,'receiptSHA256':rows[sequence-1][2],'configurationSHA256':self.config_digest,'collectorAcquisitionBound':True,'assetTruthQualified':False,
                'timeBasis':'SIGNED_SIMULATOR_OBSERVATION' if statement else self.config['timeBasis'],'clockConfidence':'SIMULATED_CLOCK_BOUND' if statement else self.config['clockConfidence'],'simulatorEvidenceVerified':statement is not None,'observations':observations,'plausibility':plausibility,'nativeSourceDraft':native_draft,'nativeSourceWritten':False,'controlAction':'DENY','behavioralCasesRun':0}

    def native_deliveries(self):
        with closing(self.connect()) as c:
            c.execute('BEGIN');rows,consumed,_,_=self.state(c)
            intents=c.execute('SELECT sequence,revision,status FROM native_deliveries ORDER BY sequence').fetchall()
            for sequence,revision,status in intents:
                if type(sequence) is not int or not 1<=sequence<=len(rows) or not isinstance(revision,str) or not re.fullmatch('[0-9a-f]{64}',revision) or status not in {'PENDING','ACKNOWLEDGED'} or (status=='ACKNOWLEDGED' and sequence>consumed):
                    raise ValueError('Invalid durable native delivery intent')
            return [{'sequence':seq,'revision':rev,'status':status} for seq,rev,status in intents]

    def begin_native_delivery(self,sequence,revision):
        if type(sequence) is not int or not isinstance(revision,str) or not re.fullmatch('[0-9a-f]{64}',revision):raise ValueError('Invalid delivery scope')
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');rows,consumed,_,_=self.state(c)
            if sequence!=consumed+1 or sequence>len(rows) or c.execute("SELECT 1 FROM native_deliveries WHERE status='PENDING' OR sequence=?",(sequence,)).fetchone():raise ValueError('Native delivery is replayed or unresolved')
            c.execute("INSERT INTO native_deliveries VALUES(?,?,'PENDING')",(sequence,revision));c.commit()

    def acknowledge_native_delivery(self,sequence,revision):
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');_,consumed,_,_=self.state(c)
            if sequence>consumed or c.execute('SELECT revision,status FROM native_deliveries WHERE sequence=?',(sequence,)).fetchone()!=(revision,'PENDING'):raise ValueError('Native acknowledgement scope/state mismatch')
            c.execute("UPDATE native_deliveries SET status='ACKNOWLEDGED' WHERE sequence=?",(sequence,));c.commit()

    def cancel_unconsumed_delivery(self,sequence,revision):
        # A synchronous pre-consumption refusal has no ambiguous native outcome.
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');_,consumed,_,_=self.state(c)
            if consumed<sequence:c.execute("DELETE FROM native_deliveries WHERE sequence=? AND revision=? AND status='PENDING'",(sequence,revision))
            c.commit()
