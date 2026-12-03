#!/usr/bin/env python3
"""Authenticate a declared opening checkpoint before creating the simulated plant."""
import argparse
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import secrets
from run_integrated_accounting import provider_read
from run_sunspec_peer_probe import ROOT,module,environment,context,pin
from run_bound_storage_provider import run as run_provider


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def expected_opening(selector,nonce):
    profile=json.loads((ROOT/selector['profilePath']).read_text())
    history=json.loads((ROOT/profile['historyPath']).read_text())
    snapshot={'storageAssetId':history['storageAssetId'],'boundaryId':'FACILITY_PCC','sourceLedgerSHA256':history['sourceLedgerSHA256'],'profile':profile}
    request={'kind':'TEST_ONLY_OPENING_CHECKPOINT_REQUEST','requestNonce':nonce,'runId':'bound.sqlite.oracle.v1','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),'selector':deepcopy(selector),'snapshotSHA256':digest(snapshot)}
    response={'kind':'TEST_ONLY_OPENING_CHECKPOINT_RESPONSE','requestNonce':nonce,'runId':request['runId'],'sourceManifestSHA256':request['sourceManifestSHA256'],'selector':deepcopy(selector),'snapshot':snapshot}
    return request,response


def validate_response(request,response):
    if not isinstance(response,dict) or set(response)!={'kind','requestNonce','runId','sourceManifestSHA256','selector','snapshot'}:raise ValueError('Unsupported opening response fields')
    if response['kind']!='TEST_ONLY_OPENING_CHECKPOINT_RESPONSE':raise ValueError('Unsupported opening response kind')
    for field in ['requestNonce','runId','sourceManifestSHA256','selector']:
        if response[field]!=request[field]:raise ValueError('Opening request binding differs: '+field)
    if digest(response['snapshot'])!=request['snapshotSHA256']:raise ValueError('Opening snapshot differs from predeclared source commitment')
    return deepcopy(response['selector'])


MUTATIONS={
    'old-nonce':lambda x:x.update(requestNonce='0'*64),
    'other-run':lambda x:x.update(runId='unrelated.plant'),
    'manifest':lambda x:x.update(sourceManifestSHA256='0'*64),
    'profile-path':lambda x:x['selector'].update(profilePath='assets/unapproved.json'),
    'history':lambda x:x['snapshot']['profile'].update(historySHA256='0'*64),
    'asset':lambda x:x['snapshot'].update(storageAssetId='other.asset'),
    'boundary':lambda x:x['snapshot'].update(boundaryId='OTHER_BOUNDARY'),
    'energy':lambda x:x['snapshot']['profile'].update(storedEnergyKWh='5'),
    'carbon':lambda x:x['snapshot']['profile'].update(carriedGCO2e='0'),
    'counter':lambda x:x['snapshot']['profile']['meterEndpoint'].update(blockHex='00')}


def run(output,ci,localai):
    output=Path(output).resolve();ci=Path(ci).resolve();localai=Path(localai).resolve()
    if output.exists() or output.is_relative_to(ROOT):raise ValueError('New external private output required')
    output.mkdir(mode=0o700)
    files=[ROOT/'tools/run_authenticated_storage_opening.py',ROOT/'tools/run_integrated_accounting.py',ROOT/'tools/run_bound_storage_provider.py',ROOT/'tools/verify_bound_storage_opening.py',ROOT/'tools/resolve_storage_opening.mjs',ci/'scripts/lib/re_pki.py',ci/'config/transport-profile.json',localai/'services/api/core/lane_tls.py']
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};reads=[];rejections=[];gate={}
    pki=module('authenticated_opening_pki',ci/'scripts/lib/re_pki.py');tls=module('authenticated_opening_tls',localai/'services/api/core/lane_tls.py')
    def initialize(selector,work):
        if (work/'plant').exists():raise ValueError('Opening authentication must precede plant creation')
        request,payload=expected_opening(selector,secrets.token_hex(32))
        (output/'opening-request.json').write_text(json.dumps(request,indent=2)+'\n')
        with environment({'RE_PKI_DIR':str(output/'private-opening-pki')}):
            pki.init();pki.issue('opening-source','server',[],['127.0.0.1'],None);pki.issue('opening-consumer','client',[],[],None);pki.issue('other-source','server',[],['127.0.0.1'],None);pki.issue('other-consumer','client',[],[],None)
            sm,cm,wm=pki.paths('opening-source'),pki.paths('opening-consumer'),pki.paths('other-source')
            server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
            def acquire(label,data):
                received,trace,body=provider_read(data,server,client,sp,cp,resource='/opening-checkpoint',request_payload=request)
                expected_request=hashlib.sha256(json.dumps(request,separators=(',',':')).encode()).hexdigest()
                if set(trace)!={'server','client','requestBodySHA256'} or trace['requestBodySHA256']!=expected_request or trace['client']['peerCertificateSHA256']!=sp or trace['server']['peerCertificateSHA256']!=cp:raise ValueError('Opening mutual authentication/request transport binding failed')
                try:selected=validate_response(request,received);ok=True;reason=None
                except ValueError as error:selected=None;ok=False;reason=str(error)
                if (work/'plant').exists():raise ValueError('Opening response created a plant before gate completion')
                record={'label':label,'at':datetime.now(timezone.utc).isoformat(),'request':request,'received':received,'transport':trace,'responseBodySHA256':body,'acceptedForComparison':ok,'reason':reason,'plantNotCreated':True}
                path=output/(label+'.json');path.write_text(json.dumps(record,indent=2)+'\n');path.chmod(0o600)
                reads.append({'label':label,'receiptSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'acceptedForComparison':ok})
                return selected,path
            chosen,_=acquire('opening-initial',payload)
            if chosen is None:raise ValueError('Healthy opening snapshot refused')
            for name,change in MUTATIONS.items():
                altered=deepcopy(payload);change(altered);selected,_=acquire('opening-negative-'+name,altered)
                rejections.append({'name':name,'refused':selected is None})
                if selected is not None:raise ValueError('Opening mutation accepted: '+name)
            wrong=context(tls,wm,True)
            if pin(wm['cert'])==sp:raise ValueError('Wrong-role identity was not distinct')
            try:provider_read(payload,wrong,client,sp,cp,resource='/opening-checkpoint',request_payload=request)
            except (OSError,ValueError) as error:
                if 'peer identity mismatch' not in str(error):raise
                rejections.append({'name':'other-source-certificate','refused':True,'reason':str(error)})
            else:raise ValueError('Other source certificate accepted')
            wrong_client_material=pki.paths('other-consumer');wrong_client=context(tls,wrong_client_material)
            if pin(wrong_client_material['cert'])==cp:raise ValueError('Wrong consumer identity was not distinct')
            try:provider_read(payload,server,wrong_client,sp,cp,resource='/opening-checkpoint',request_payload=request)
            except (OSError,ValueError) as error:rejections.append({'name':'other-consumer-certificate','refused':True,'reason':type(error).__name__})
            else:raise ValueError('Other consumer certificate accepted')
            selected,path=acquire('opening-final',payload)
            if selected!=chosen:raise ValueError('Healthy final opening did not recover')
            evidence_sha=hashlib.sha256(path.read_bytes()).hexdigest();gate.update(evidenceSHA256=evidence_sha,requestSHA256=digest(request),peerCertificateSHA256=sp)
            return {**selected,'handoffEvidenceSHA256':evidence_sha}
    provider=run_provider(output/'provider',ci,localai,initialization_factory=initialize)
    journal=json.loads((output/'provider/device/journal.json').read_text())
    linked=journal['initialization'].get('handoffEvidenceSHA256')==gate.get('evidenceSHA256')==provider['deviceOracle'].get('openingHandoffEvidenceSHA256')
    unchanged=all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p)] for p in files)
    report={'kind':'ACTUAL_AUTHENTICATED_OPENING_AND_FACTOR_JOIN_NOT_ACCEPTANCE','result':'PASS' if provider['result']=='PASS' and linked and unchanged and len(rejections)==12 and all(x['refused'] for x in rejections) else 'FAIL',
            'openingReads':reads,'openingRejections':rejections,'openingGate':gate,'openingEvidenceBoundIntoPersistedJournal':linked,'openingHandoffTransportAuthenticated':True,
            'openingHistoricalSensingAuthenticated':False,'coreReplayPerformsNetworkAuthentication':False,
            'provider':provider,'sourceSHA256':before,'listedSourcesUnchanged':unchanged,'engineeringReview':'PENDING',
            'productionIdentityApproved':False,'fullAcceptanceCasesRun':0,'physicalCertification':False,'domainAdmission':False,'controlAction':'DENY'}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n');(output/'report.json').chmod(0o600)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);p.add_argument('--test-only',action='store_true',required=True);a=p.parse_args()
    report=run(a.output,a.ci_root,a.localai_root);print(json.dumps(report,indent=2));raise SystemExit(report['result']!='PASS')
