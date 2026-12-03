#!/usr/bin/env python3
"""Join actual initialized SQLite device receipts to a pinned-mTLS synthetic provider."""
import argparse
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
from run_integrated_accounting import provider_read,worker
from run_sunspec_peer_probe import ROOT,module,environment,context,pin
from verify_bound_storage_opening import run as run_device

MUTATIONS={
    'revision':lambda x:x['factors'][0]['factor'].update(revision='UNAPPROVED_REVISION'),
    'value':lambda x:x['factors'][0]['factor'].update(intensity='0'),
    'geography':lambda x:x['factors'][0]['factor']['basis'].update(geography='WRONG_ZONE'),
    'event-binding':lambda x:x['factors'][0].update(eventSHA256='0'*64),
    'coverage':lambda x:x['factors'].pop(),
    'request-injection':lambda x:x.update(factorRequest={'kind':'PROVIDER_SELF_APPROVAL'}),
    'rights':lambda x:x['factors'][0]['factor'].update(rights='UNAUTHORIZED_PURPOSE'),
    'unknown-intensity':lambda x:x['factors'][0]['factor'].update(intensity=None)}

def evaluate_received(built,response):
    if not isinstance(response,dict) or set(response)!={'factors'}:raise ValueError('Provider may supply only factor values, never its request or journal')
    candidate=deepcopy(built)
    candidate['carbonLedger']['factors']=deepcopy(response['factors'])
    return worker('EVALUATE_INITIALIZED',input=candidate)


def run(output,ci,localai,initialization_factory=None):
    output=Path(output).resolve();ci=Path(ci).resolve();localai=Path(localai).resolve()
    if output.exists() or output.is_relative_to(ROOT):raise ValueError('New private output outside package required')
    output.mkdir(mode=0o700)
    pki=module('bound_provider_pki',ci/'scripts/lib/re_pki.py');tls=module('bound_provider_tls',localai/'services/api/core/lane_tls.py')
    sources=[ROOT/'tools/run_bound_storage_provider.py',ROOT/'tools/integrated_accounting_worker.mjs',ROOT/'tools/run_integrated_accounting.py',ROOT/'tools/verify_bound_storage_opening.py',ci/'scripts/lib/re_pki.py',ci/'config/transport-profile.json',localai/'services/api/core/lane_tls.py']
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    reads=[];negatives=[]
    with environment({'RE_PKI_DIR':str(output/'private-pki')}):
        pki.init();pki.issue('provider','server',[],['127.0.0.1'],None);pki.issue('consumer','client',[],[],None)
        sm,cm=pki.paths('provider'),pki.paths('consumer');server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
        def projection(journal,work):
            built=worker('BUILD_INITIALIZED',journal=journal)
            if not built['ok']:raise ValueError(built['error'])
            original=built['input'];request_before=deepcopy(original['factorRequest']);payload={'factors':deepcopy(original['carbonLedger']['factors'])}
            def acquire(label,data):
                received,trace,body_sha=provider_read(data,server,client,sp,cp)
                if set(trace)!={'server','client'} or trace['client']['peerCertificateSHA256']!=sp or trace['server']['peerCertificateSHA256']!=cp:raise ValueError('Both pinned authenticated peers required')
                receipt={'label':label,'acquiredAt':datetime.now(timezone.utc).isoformat(),'providerBodySHA256':body_sha,'transport':trace}
                try:result=evaluate_received(original,received)
                except ValueError as error:result={'ok':False,'error':str(error)}
                receipt['result']=result
                path=output/(label+'.json');path.write_text(json.dumps(receipt,indent=2)+'\n');path.chmod(0o600)
                reads.append({'label':label,'receiptSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'providerBodySHA256':body_sha,'transport':trace})
                return result
            positive=acquire('initial',payload)
            if not positive['ok']:raise ValueError('Healthy initialized provider projection refused')
            for label,change in MUTATIONS.items():
                mutated=deepcopy(payload);change(mutated);result=acquire('negative-'+label,mutated)
                negatives.append({'label':label,'refused':result['ok'] is False,'reason':result.get('error')})
                if result['ok']:raise ValueError('Provider mutation accepted: '+label)
            final=acquire('fresh-after-negatives',payload)
            if not final['ok'] or final['result']!=positive['result']:raise ValueError('Approved healthy response did not recover unchanged')
            if original['factorRequest']!=request_before:raise ValueError('Provider response modified predeclared request')
            return {'kind':'ACTUAL_AUTHENTICATED_INITIALIZED_STORAGE_PROJECTION','allocation':final['result'],'factorRequest':request_before,'providerAcquisition':'ACTUAL_PINNED_MTLS_SYNTHETIC_FACTOR_PROVIDER','providerReadCount':len(reads),'providerRejections':negatives,'controlAction':'DENY'}
        device=run_device(output/'device',projection_factory=projection,initialization_factory=initialization_factory)
    unchanged=all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p)] for p in sources)
    report={'kind':'ACTUAL_BOUND_STORAGE_AUTHENTICATED_PROVIDER_JOIN_NOT_ACCEPTANCE','result':'PASS' if device['result']=='PASS' and unchanged and len(negatives)==8 and all(x['refused'] for x in negatives) else 'FAIL',
            'at':datetime.now(timezone.utc).isoformat(),'deviceOracle':device,'providerReads':reads,'negativeChecks':negatives,
            'healthyReadBeforeAndAfter':len(reads)==10,'predeclaredRequestPreserved':True,'sourceSHA256':before,'listedSourcesUnchanged':unchanged,
            'authenticatedFactorProviderChannel':True,'providerIdentity':'CI_ISSUED_TASK_LOCAL_SYNTHETIC_IDENTITY_NOT_PRODUCTION_ALLOWLIST',
            'authenticatedOpeningHandoff':False,'engineeringReview':'PENDING','fullAcceptanceCasesRun':0,'domainAdmission':False,'controlAction':'DENY'}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n');(output/'report.json').chmod(0o600)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);p.add_argument('--test-only',action='store_true',required=True);a=p.parse_args()
    result=run(a.output,a.ci_root,a.localai_root);print(json.dumps(result,indent=2));raise SystemExit(result['result']!='PASS')
