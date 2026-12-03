#!/usr/bin/env python3
"""Execute selected AC cases through actual simulated meter/provider/accounting paths.

Execution outcomes are candidate evidence, never independent admission approval.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo
from run_sunspec_peer_probe import ROOT, module, environment, context, pin
from sunspec_tls_peer import check_peer, check_context


def sha(value): return hashlib.sha256(value).hexdigest()
def write(path,value): path.write_text(json.dumps(value,indent=2)+'\n')
def rational(value): return Fraction(int(value['numerator']),int(value['denominator']))


def worker(operation, **args):
    result=subprocess.run(['node',str(ROOT/'tools/integrated_accounting_worker.mjs')],input=json.dumps({'operation':operation,**args}),capture_output=True,text=True,timeout=30,check=True)
    return json.loads(result.stdout)


def provider_read(payload,server,client,server_pin,client_pin,action=None,resource='/factors',request_payload=None):
    if resource not in {'/factors','/opening-checkpoint'} or ((resource=='/opening-checkpoint')!=(request_payload is not None)):raise ValueError('Unsupported provider resource/request mode')
    check_context(server,server=True)
    request_body=None if request_payload is None else json.dumps(request_payload,separators=(',',':')).encode()
    if request_body is not None and not 0<len(request_body)<=16384:raise ValueError('Opening request bound')
    trace={}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            if request_body is not None:self.send_error(405);return
            self.respond()
        def do_POST(self):
            trace['server']=check_peer(self.connection,client_pin)
            if request_body is None or self.path!=resource:self.send_error(405);return
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384:self.send_error(413);return
            received=self.rfile.read(length)
            if received!=request_body:self.send_error(400);return
            trace['requestBodySHA256']=sha(received)
            self.respond()
        def respond(self):
            trace['server']=check_peer(self.connection,client_pin)
            if self.path!=resource: self.send_error(404); return
            body=json.dumps(payload,separators=(',',':')).encode()
            if len(body)>16384: raise ValueError('Factor response bound')
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    class Server(HTTPServer):
        def get_request(self):
            raw,address=super().get_request();raw.settimeout(3)
            try:return server.wrap_socket(raw,server_side=True),address
            except BaseException:raw.close();raise
    with Server(('127.0.0.1',0),Handler) as httpd,ThreadPoolExecutor(max_workers=1) as executor:
        httpd.timeout=3;future=executor.submit(httpd.handle_request)
        if action is not None:
            result=action(httpd.server_port);future.result(timeout=5)
            return result,trace,None
        connection=HTTPSConnection('127.0.0.1',httpd.server_port,context=client,timeout=3)
        try:
            connection.connect();trace['client']=check_peer(connection.sock,server_pin)
            connection.request('GET' if request_body is None else 'POST',resource,body=request_body,headers={} if request_body is None else {'Content-Type':'application/json'});response=connection.getresponse();body=response.read(16385)
            if response.status!=200 or len(body)>16384: raise ValueError('Provider response refused')
        finally:connection.close()
        future.result(timeout=5)
    return json.loads(body),trace,sha(body)


def verify_totals(result,energy,mass,intensity,export=Fraction(0)):
    if not result['ok']: raise ValueError(result.get('error','Accounting engine failure'))
    r=result['result']
    if not r['eligible'] or rational(r['importedKWh'])!=energy or rational(r['allocatedEmissionsGCO2e'])!=mass or rational(r['exportedKWhSeparate'])!=export:
        raise ValueError('Independent energy/mass oracle mismatch')
    if intensity is None:
        if r['intensityGCO2ePerKWh'] is not None or r['intensityStatus']!='UNDEFINED_ZERO_IMPORTED_ENERGY': raise ValueError('Zero denominator converted to intensity')
    elif rational(r['intensityGCO2ePerKWh'])!=intensity: raise ValueError('Independent intensity oracle mismatch')
    if r['exportCreditApplied'] or r['controlAction']!='DENY': raise ValueError('Accounting claimed export/control authority')
    if r.get('factorRequestBound') is not True: raise ValueError('Accounting lacks predeclared factor-request binding')


def run(work,ci,localai):
    work=work.resolve()
    if work.is_relative_to(ROOT) or work.is_symlink() or work.stat().st_mode&0o077: raise ValueError('Private external evidence directory required')
    if (work/'execution.json').exists(): raise ValueError('Existing execution evidence must not be replaced')
    pki=module('accounting_acceptance_pki',ci/'scripts/lib/re_pki.py');tls=module('accounting_acceptance_tls',localai/'services/api/core/lane_tls.py')
    cases=json.loads((ROOT/'acceptance/cases.json').read_text())['cases'];artifacts=[];outcomes={}
    started=datetime.now(timezone.utc).isoformat()
    def record(name,data):
        path=work/(name+'.json');write(path,data);artifacts.append({'path':path.name,'sha256':sha(path.read_bytes())})
    profile=json.loads((ROOT/'assets/meter-energy-profile.json').read_text())
    def meter_energy(data):
        energy=Fraction(0);export=Fraction(0)
        for event in data['journal']['events']:
            if event['operation']!='STEP' or not event['receipt']['applied'] or event['receipt']['replayed']:continue
            interval=event['receipt']['meterInterval']['input']
            start,end=[bytes.fromhex(interval[k]['blockHex']) for k in ['start','end']]
            offset=profile['points']['TotWh_SF']['offset']*2
            exponent=int.from_bytes(end[offset:offset+2],'big',signed=True)
            if int.from_bytes(start[offset:offset+2],'big',signed=True)!=exponent:raise ValueError('Scale changed')
            scale=Fraction(10)**exponent/1000
            for point,target in [('TotWhImp','import'),('TotWhExp','export')]:
                offset=profile['points'][point]['offset']*2
                delta=int.from_bytes(end[offset:offset+4],'big')-int.from_bytes(start[offset:offset+4],'big')
                if delta<0:raise ValueError('Counter reset')
                if target=='import':energy+=delta*scale
                else:export+=delta*scale
        return energy,export
    with environment({'RE_PKI_DIR':str(work/'private-pki')}):
        pki.init();pki.issue('provider','server',[],['127.0.0.1'],None);pki.issue('consumer','client',[],[],None)
        sm,cm=pki.paths('provider'),pki.paths('consumer');server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
        def evaluate(label,variant='weighted',mutate=None):
            built=worker('BUILD',variant=variant)
            if not built['ok']:raise ValueError(built['error'])
            data=built['input'];factor_request=deepcopy(built['factorRequest']);payload={'factors':deepcopy(data['factors'])}
            if mutate:mutate(payload)
            received,transport,body_sha=provider_read(payload,server,client,sp,cp)
            data['factors']=received['factors'];result=worker('EVALUATE',input=data,factorRequest=factor_request)
            record(label,{'input':data,'factorRequest':factor_request,'result':result,'transport':transport,'providerBodySHA256':body_sha,'acquiredAt':datetime.now(timezone.utc).isoformat()})
            return data,result
        def case(case_id,fn):
            try:detail=fn();outcomes[case_id]={'executionStatus':'EXECUTED_PASS_PENDING_REVIEW','detail':detail}
            except Exception as error:outcomes[case_id]={'executionStatus':'EXECUTED_FAIL','detail':str(error)}
        def intensity_absolute():
            a,ra=evaluate('AC26-baseline','baseline');b,rb=evaluate('AC26-increased','increased')
            if meter_energy(a)[0]!=Fraction(1,2) or meter_energy(b)[0]!=1:raise ValueError('Independent register oracle mismatch')
            verify_totals(ra,Fraction(1,2),Fraction(200),Fraction(400));verify_totals(rb,Fraction(1),Fraction(300),Fraction(300))
            return 'Imported energy .5 -> 1 kWh; intensity 400 -> 300 gCO2e/kWh; emissions 200 -> 300 gCO2e. No reduction claim.'
        case('AC26',intensity_absolute)
        def incompatible():
            for field,value in [('gasBasis','CO2'),('emissionsScope','LIFECYCLE'),('signalType','MARGINAL'),('reportingBasis','MARKET_BASED'),('gwpBasis','OTHER_GWP')]:
                _,r=evaluate('AC27-'+field,mutate=lambda x,f=field,v=value:x['factors'][0]['factor']['basis'].update({f:v}))
                if r['ok'] or 'basis mismatch' not in r.get('error',''):raise ValueError('Incompatible basis not explicitly rejected: '+field)
            return 'All five incompatible basis variants rejected after actual provider reads.'
        case('AC27',incompatible)
        def boundaries():
            built=worker('BUILD_BOUNDARY')
            if not built['ok']:raise ValueError(built['error'])
            received,transport,body_sha=provider_read(built['input'],server,client,sp,cp)
            result=worker('EVALUATE_BOUNDARY',input=received)
            record('AC28-boundary',{'input':received,'result':result,'transport':transport,'providerBodySHA256':body_sha,'acquiredAt':datetime.now(timezone.utc).isoformat()})
            if not result['ok']:raise ValueError(result['error'])
            r=result['result'];a,b=r['zones']
            expected=[(a,10,4,100,100,1000,400),(b,2,8,500,200,1000,1600)]
            for zone,g,c,pi,ci,pm,cm in expected:
                for actual,want in [(zone['production']['energyKWh'],g),(zone['consumption']['energyKWh'],c),(zone['production']['intensityGCO2ePerKWh'],pi),(zone['consumption']['intensityGCO2ePerKWh'],ci),(zone['production']['emissionsGCO2e'],pm),(zone['consumption']['emissionsGCO2e'],cm),(zone['flow']['energyKWh'],6),(zone['flow']['carriedEmissionsGCO2e'],600)]:
                    if rational(actual)!=Fraction(want):raise ValueError('Independent two-zone boundary oracle mismatch')
            if a['flow']['direction']!='EXPORT' or b['flow']['direction']!='IMPORT' or b['flow']['sourceZoneId']!='SYNTHETIC_A' or rational(r['totalConsumptionEmissionsGCO2e'])!=2000 or rational(r['totalProductionEmissionsGCO2e'])!=2000 or r['controlAction']!='DENY':raise ValueError('Boundary flow lineage/conservation mismatch')
            for label,change in [('imbalance',{'transferKw':'7'}),('basis',{'basis':'MARGINAL'}),('unknown',{'quality':'UNKNOWN'})]:
                payload=deepcopy(built['input']);payload.update(change)
                payload,trace,digest=provider_read(payload,server,client,sp,cp)
                rejected=worker('EVALUATE_BOUNDARY',input=payload)
                record('AC28-'+label,{'input':payload,'result':rejected,'transport':trace,'providerBodySHA256':digest})
                if rejected['ok']:raise ValueError('Invalid boundary source accepted: '+label)
            return 'Import-heavy B: local production 500 vs consumption 200 gCO2e/kWh; 6 kWh/600 g flow from A; global 2000 g conserved without double counting.'
        case('AC28',boundaries)
        def weighting():
            data,r=evaluate('AC29-weighted');e,x=meter_energy(data)
            if (e,x)!=(Fraction(3,4),Fraction(1,4)):raise ValueError('Independent register totals disagree')
            verify_totals(r,e,Fraction(250),Fraction(1000,3),x)
            data,r=evaluate('AC29-zero','zero');e,x=meter_energy(data)
            if (e,x)!=(0,Fraction(1,4)):raise ValueError('Zero-import meter oracle disagrees')
            verify_totals(r,e,Fraction(0),None,x)
            return 'Uneven energy weighting exactly 1000/3; zero imported denominator explicitly undefined; exports separate.'
        case('AC29',weighting)
        def source_scope():
            mutations=[('region',lambda x:x['factors'][0]['factor']['basis'].update(geography='WRONG_REGION')),
                ('interval',lambda x:x['factors'][0]['factor'].update(intervalEnd='2026-11-25T00:14:00.000Z')),
                ('rights',lambda x:x['factors'][0]['factor'].update(rights='UNAUTHORIZED_PURPOSE')),
                ('revision',lambda x:x['factors'][0]['factor'].update(revision='UNAPPROVED_REVISION'))]
            failed=[]
            for label,mutation in mutations:
                _,r=evaluate('AC33-'+label,mutate=mutation)
                if r['ok']:failed.append(label+' accepted without authorized scope')
            if failed:raise ValueError('; '.join(failed))
            return 'All region/interval/rights/revision mismatches rejected.'
        case('AC33',source_scope)
    blockers={
      **{f'AC{i:02d}':'Complete reviewed grid/lifecycle/authorization/protection scenario and independent service/readback oracle are not wired to an integrated case runner.' for i in range(1,26)},
      'AC28':'Production and consumption flow series are not both implemented by the import-only ledger.',
      'AC30':'Opening carbon lineage and auxiliary/idle loss accounting remain incomplete.',
      'AC31':'Counterfactual avoided-emissions implementation and reviewed allocation method are absent.',
      'AC32':'Provider outage is not integrated with a qualified continuing local-control scenario.',
      'AC34':'Full carbon proposal-to-authorized safe dispatch acceptance path is not implemented.',
      'AC35':'Revision archive has no actual carbon-bound dispatch receipt for this acceptance case.',
      'AC36':'Rights-approved indexed retrieval, tenant enforcement and full disclosure corpus are not available.',
      'AC37':'Qualified model/retrieval citation and source-change invalidation path is absent.',
      'AC38':'Actual scoped model-loss path is not integrated with approved continuing deterministic control.',
      'AC39':'Complete reviewed artifact/model allowlist, SBOM/rights and restore acceptance are unavailable.',
      'AC40':'Component TLS probes do not commission every required conduit/identity or supply owner dispositions.',
      'AC41':'Official exact-source multi-engine/follower/semantic admission runner has not been prepared.',
      'AC42':'Independent tested-head admission/reviewer/merge evidence cannot be substituted by this run.',
      'AC43':'Complete incident closeout and independent requalification are unavailable.'}
    rows=[{'caseId':c['id'],'title':c['title'],**(outcomes[c['id']] if c['id'] in outcomes else {'executionStatus':'BLOCKED_NOT_EXECUTED','detail':blockers[c['id']]})} for c in cases]
    report={'kind':'CANDIDATE_SIMULATED_PROVIDER_INTEGRATION_EXECUTION_NOT_ADMISSION','startedAt':started,'completedAt':datetime.now(timezone.utc).isoformat(),'clientDate':datetime.now(ZoneInfo('America/Los_Angeles')).date().isoformat(),'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'sourceManifestSHA256':sha((ROOT/'asset-manifest.json').read_bytes()),'externalSourcePins':{'ciPkiSHA256':sha((ci/'scripts/lib/re_pki.py').read_bytes()),'ciTransportProfileSHA256':sha((ci/'config/transport-profile.json').read_bytes()),'localaiTlsSHA256':sha((localai/'services/api/core/lane_tls.py').read_bytes())},'evidenceDirectory':str(work),'cases':rows,'artifacts':artifacts,'counts':{s:sum(x['executionStatus']==s for x in rows) for s in ['EXECUTED_PASS_PENDING_REVIEW','EXECUTED_FAIL','BLOCKED_NOT_EXECUTED']},'admissionVerified':False,'caseBaselineUpdated':False,'physicalCertification':False,'operatingControl':'DENY','scope':'Actual Node simulator/meter/accounting engine plus actual CI-issued pinned-mTLS synthetic factor provider; no unit tests substituted for executions.'}
    write(work/'execution.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work-dir',type=Path,required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True)
    a=p.parse_args();report=run(a.work_dir,a.ci_root,a.localai_root);print(json.dumps(report,indent=2));raise SystemExit(1 if report['counts']['EXECUTED_FAIL'] else 0)
