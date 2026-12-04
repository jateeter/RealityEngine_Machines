"""Frozen signed-source reconstruction; no current peer/lease/operating authority."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
from observation_inbox import ROOT,digest,encode
from simulator_evidence import verify
from screen_observation_oracle import screen
from draft_observation_sources import draft
from build_observation_candidate import rows
from native_observation_fanout import RequiredNativeFanout,FIELDS


def frozen(path,expected,limit):
    path=Path(path)
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('External SHA256 commitment required')
    if path.is_symlink() or not path.is_file() or path.stat().st_size>limit:raise ValueError('Bounded regular frozen evidence required')
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Frozen evidence commitment mismatch')
    return data


def member_evidence(result):
    if not isinstance(result,dict) or set(result)!=FIELDS|{'requiredMembers','memberResults','fanoutScope'} or result.get('fanoutScope')!='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM' or result.get('requiredMembers')!=['cpp','lsp','scala']:
        raise ValueError('Frozen source lacks all three voting-runtime members')
    if not isinstance(result.get('memberResults'),dict) or set(result.get('memberResults',{}))!={'cpp','lsp','scala'}:raise ValueError('Frozen member coverage mismatch')
    common=RequiredNativeFanout.validate({key:result[key] for key in FIELDS})
    for name in ['cpp','lsp','scala']:
        if RequiredNativeFanout.validate(result['memberResults'][name])!=common:raise ValueError('Frozen source members disagree')
    if not common['ingested']:raise ValueError('Frozen source delivery was not ingested')


def reconstruct(report_path,report_sha,inbox_path,inbox_sha,work):
    report=json.loads(frozen(report_path,report_sha,16777216));frozen(inbox_path,inbox_sha,67108864)
    if report.get('result')!='PASS' or report.get('nativeMembers')!=['cpp','lsp','scala'] or not report.get('sharedPlantStream'):
        raise ValueError('Successful shared three-runtime source report required')
    work=Path(work)
    if work.exists() or work.resolve().is_relative_to(ROOT.parents[2]):raise ValueError('New private reconstruction directory required')
    work.mkdir(mode=0o700)
    references={}
    for case,values in report['cases'].items():
        for phase,qualification in [('warmup',values['warmupQualification']['qualification']),('fresh',values['qualification'])]:
            sequence=qualification['receipt']['sequence']
            if sequence in references:raise ValueError('Repeated frozen source sequence')
            member_evidence(qualification['delivery']['nativeResult'])
            references[sequence]=(case,phase,qualification)
    with sqlite3.connect(Path(inbox_path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA query_only=ON')
        cfg_raw=c.execute('SELECT config FROM metadata WHERE id=1').fetchone()[0]
        if len(cfg_raw.encode())>16384:raise ValueError('Oversized frozen configuration')
        cfg=json.loads(cfg_raw)
        receipts=c.execute('SELECT sequence,body,digest FROM receipts ORDER BY sequence LIMIT 101').fetchall()
        proofs=c.execute('SELECT local_sequence,body,digest FROM simulator_evidence ORDER BY local_sequence LIMIT 101').fetchall()
        deliveries=c.execute('SELECT sequence,status FROM native_deliveries ORDER BY sequence LIMIT 101').fetchall()
    if not 1<=len(receipts)<=100 or len(proofs)!=len(receipts) or set(references)!=set(range(1,len(receipts)+1)):
        raise ValueError('Frozen source coverage mismatch')
    if deliveries!=[(n,'ACKNOWLEDGED') for n in range(1,len(receipts)+1)]:raise ValueError('Frozen delivery unresolved')
    for name,sha in cfg['sourcePins'].items():
        source=ROOT/name
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT.resolve()) or hashlib.sha256(source.read_bytes()).hexdigest()!=sha:
            raise ValueError('Frozen projection/source dependency differs from current implementation')
    oracle={tuple(r['vector']):r['output'] for r in rows()};records=[];evidence=[];last=None
    for (sequence,body,body_sha),(proof_sequence,proof_body,proof_sha) in zip(receipts,proofs):
        receipt=json.loads(body);proof=json.loads(proof_body);case,phase,reference=references[sequence]
        if sequence!=proof_sequence or digest(receipt)!=body_sha or digest(proof)!=proof_sha:
            raise ValueError('Frozen receipt/proof digest mismatch')
        if receipt!=reference['receipt'] or body_sha!=reference['delivery']['receiptSHA256']:
            raise ValueError('Frozen receipt differs from trusted source report')
        statement=verify(proof['evidence'],proof['certificate'],cfg,digest(cfg),receipt['readback']['blockHex'],
            receipt['acquiredAt'],receipt['acquiredAt'],last['sequence'] if last else 0,last['observedAt'] if last else None)
        if statement!=reference['signedStatement']:raise ValueError('Frozen signed statement differs from source report')
        reading={**cfg['readingContext'],'schemaVersion':'1.0.0','kind':'SYNTHETIC_ELECTRICAL_METER_READING',
                 'observedAt':statement['observedAt'],'receivedAt':receipt['acquiredAt'],'evaluationAt':receipt['acquiredAt'],
                 'maxAgeMs':cfg['maxAgeMs'],'quality':statement['quality'],'blockHex':receipt['readback']['blockHex'],
                 'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}
        file=work/('reading-'+str(sequence)+'.json');file.write_text(encode(reading));file.chmod(0o600)
        # Offline reconstruction uses the public projector CLI, not a live peer fallback.
        completed=subprocess.run(['node',str(ROOT/'tools/project_bedes_electrical.mjs'),str(file)],capture_output=True,text=True,timeout=30)
        (work/('projection-'+str(sequence)+'.log')).write_text(completed.stderr)
        if completed.returncode:raise ValueError('Frozen projection failed; retained log')
        observations,plausibility=screen(json.loads(completed.stdout));reconstructed=draft(observations,True,plausibility)
        if reconstructed!=proof['nativeSourceDraft']:raise ValueError('Frozen source vector differs from reconstructed signed reading')
        vector=reconstructed['vector'];expected=oracle.get(tuple(vector))
        if expected is None:raise ValueError('Frozen frame outside classifier contract')
        records.append({'id':case+'.'+phase+'.'+str(sequence),'input':vector,'seedOutput':[0]*16,'expected':expected})
        evidence.append({'sequence':sequence,'receiptSHA256':body_sha,'proofSHA256':proof_sha,
                         'candidateSHA256':reconstructed['candidateMachineSHA256'],'historicalSignatureVerified':True})
        last=statement
    frozen(inbox_path,inbox_sha,67108864);frozen(report_path,report_sha,16777216)
    result={'cases':records,'evidence':evidence,'sourceReportSHA256':report_sha,'sourceInboxSHA256':inbox_sha,
            'historicalSignatureVerification':True,'currentPeerReauthentication':False,'permissionRestored':False,
            'domainAdmission':False,'controlAction':'DENY'}
    (work/'reconstructed-frames.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
