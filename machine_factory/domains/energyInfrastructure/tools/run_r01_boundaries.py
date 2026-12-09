#!/usr/bin/env python3
"""R01-C02 supporting boundary evidence, never complete-path acceptance."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib,json,subprocess,sys
from pathlib import Path
from ac01_dispatch import ROOT,load_scenario


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def cases():
    rows=[]
    def add(name,changes,reason=None,energy=None,pcc=None):
        rows.append({'id':name,'changes':changes,'reason':reason,'energy':energy,'pcc':pcc})
    add('charge-at-ceiling',{'proposal.storagePowerKw':'-4','state.previousStorageKw':'-1'},energy='59/10',pcc='6')
    add('charge-over-ceiling',{'proposal.storagePowerKw':'-4.000001','state.previousStorageKw':'-1'},'STORAGE_POWER_LIMIT')
    add('discharge-at-ceiling',{'proposal.storagePowerKw':'4','state.previousStorageKw':'1'},energy='15/4',pcc='-2')
    add('discharge-over-ceiling',{'proposal.storagePowerKw':'4.000001','state.previousStorageKw':'1'},'STORAGE_POWER_LIMIT')
    add('step-at-ceiling',{'proposal.storagePowerKw':'3'},energy='65/16',pcc='-1')
    add('step-over-ceiling',{'proposal.storagePowerKw':'3.000001'},'POWER_STEP_LIMIT')
    add('import-at-ceiling',{'proposal.storagePowerKw':'-4','state.previousStorageKw':'-1'},energy='59/10',pcc='6')
    add('import-over-ceiling',{'proposal.storagePowerKw':'-4','state.previousStorageKw':'-1','state.otherDemandKw':'1.000001'},'IMPORT_LIMIT')
    add('export-at-ceiling',{'proposal.storagePowerKw':'4','state.previousStorageKw':'1'},energy='15/4',pcc='-2')
    add('export-over-ceiling',{'proposal.storagePowerKw':'4','state.previousStorageKw':'1','state.pvGenerationKw':'1.000001'},'EXPORT_LIMIT')
    add('reserve-exact',{'state.storedEnergyKWh':'3.625'},energy='3',pcc='0')
    add('reserve-below',{'state.storedEnergyKWh':'3.624999'},'RESERVE_VIOLATION')
    add('capacity-exact',{'state.storedEnergyKWh':'9.55','proposal.storagePowerKw':'-2'},energy='10',pcc='4')
    add('capacity-above',{'state.storedEnergyKWh':'9.550001','proposal.storagePowerKw':'-2'},'CAPACITY_VIOLATION')
    add('initial-reserve-exact',{'state.storedEnergyKWh':'3','proposal.storagePowerKw':'0'},energy='3',pcc='2')
    add('initial-reserve-below',{'state.storedEnergyKWh':'2.999999','proposal.storagePowerKw':'0'},'INITIAL_ENERGY_OUTSIDE_ENVELOPE')
    add('initial-capacity-exact',{'state.storedEnergyKWh':'10','proposal.storagePowerKw':'0'},energy='10',pcc='2')
    add('initial-capacity-above',{'state.storedEnergyKWh':'10.000001','proposal.storagePowerKw':'0'},'INITIAL_ENERGY_OUTSIDE_ENVELOPE')
    add('interval-at-ceiling',{},energy='35/8',pcc='0')
    add('interval-over-ceiling',{'proposal.intervalHours':'0.250001'},'INTERVAL_LIMIT')
    add('state-age-at-ceiling',{'evaluationAt':'2026-01-01T00:30:02.000Z','proposal.expiresAt':'2026-01-01T00:30:10.000Z'},energy='35/8',pcc='0')
    add('state-age-over-ceiling',{'evaluationAt':'2026-01-01T00:30:02.001Z','proposal.expiresAt':'2026-01-01T00:30:10.000Z'},'STALE_STATE')
    add('proposal-at-expiry',{'proposal.expiresAt':'2026-01-01T00:30:01.000Z'},'PROPOSAL_NOT_CURRENT')
    add('proposal-before-expiry',{'proposal.expiresAt':'2026-01-01T00:30:01.001Z'},energy='35/8',pcc='0')
    add('changed-load-100W-import',{'proposal.storagePowerKw':'-4','state.previousStorageKw':'-1','state.otherDemandKw':'1.1'},'IMPORT_LIMIT')
    add('unknown-telemetry',{'state.quality':'UNKNOWN'},'STATE_QUALITY_NOT_GOOD')
    add('protection-blocked',{'state.protectiveInterlocks':'BLOCKED'},'PROTECTION_NOT_HEALTHY')
    add('changed-topology',{'proposal.topologyRevision':'unreviewed'},'REVISION_BINDING_MISMATCH')
    return rows


def screens():
    baseline=json.loads((ROOT/'assets/storage-proposal-screen.json').read_text());inputs=[];matrix=cases()
    for row in matrix:
        value=deepcopy(baseline)
        for key,item in row['changes'].items():
            parts=key.split('.');target=value
            for part in parts[:-1]:target=target[part]
            target[parts[-1]]=item
        inputs.append(value)
    js="import {screenStorageProposal} from './screen_storage_proposal.mjs'; let raw=''; for await (const c of process.stdin) raw+=c; console.log(JSON.stringify(JSON.parse(raw).map(x=>screenStorageProposal(x))));"
    child=subprocess.run(['node','--input-type=module','-e',js],cwd=ROOT/'tools',input=json.dumps(inputs),capture_output=True,text=True,check=True,timeout=30)
    values=json.loads(child.stdout);results=[]
    if len(values)!=len(matrix):raise ValueError('Screen matrix coverage differs')
    for row,value in zip(matrix,values):
        expected=row['reason']
        if value['eligibleForFurtherSimulation'] is not (expected is None) or (expected and expected not in value['reasons']):raise ValueError('Boundary verdict differs: '+row['id'])
        if any(value[k] is not False for k in ['operationallyAuthorized','engineeringApproved','executionPathAvailable']) or value['controlAction']!='DENY':raise ValueError('Screen granted authority')
        if expected is None:
            for field,want in [('nextStoredKWh',row['energy']),('netImportKw',row['pcc'])]:
                actual=value['calculations'][field]
                if F(int(actual['numerator']),int(actual['denominator']))!=F(want):raise ValueError('Independent boundary arithmetic differs: '+row['id'])
        results.append({'id':row['id'],'result':'PASS','layer':'ACTUAL_PROPOSAL_SCREEN_NOT_NATIVE_EXECUTION','expectedReason':expected,'observedReasons':value['reasons'],'calculations':value['calculations']})
    return results


def scoped_profiles(output):
    # Only clone the exact files consumed by load_scenario; no production asset edits.
    scenario,_=load_scenario();results=[]
    changes=[('load','criticalDemandKw','2.1'),('other-load','otherDemandKw','1.1'),('pv','pvGenerationKw','1.1'),
             ('efficiency','dischargeEfficiency','0.72'),('charge-efficiency','chargeEfficiency','0.8'),
             ('opening-energy','openingStoredKWh','3'),('duration','intervalHours','0.250001'),('previous-setpoint','previousStorageKw','0')]
    clone=output/'scope-fixture'
    for name in ['assets/ac01-dispatch-scenario.json',*scenario['sourcePins']]:
        p=clone/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    for ident,field,value in changes:
        modified=deepcopy(scenario);modified['parameters'][field]=value
        (clone/'assets/ac01-dispatch-scenario.json').write_text(json.dumps(modified))
        try:load_scenario(clone)
        except ValueError as error:reason=str(error)
        else:raise ValueError('Unreviewed scenario parameter accepted: '+ident)
        results.append({'id':'scope-'+ident,'layer':'ACTUAL_SCENARIO_GATE_BEFORE_NATIVE_WORK','result':'PASS','refusal':reason,'nativeWorkersStarted':0,'adapterCalls':0})
    return results


def utility_boundaries(output,ci_root,localai_root):
    import time
    from ac01_utility_source import UtilityRequestSource,statement,MAX_AGE_MS
    from simulator_evidence import sign
    from run_sunspec_peer_probe import module,environment,context,pin
    from utility_tls_peer import pair
    pki=module('r01_pki',ci_root/'scripts/lib/re_pki.py')
    tls=module('r01_tls',localai_root/'services/api/core/lane_tls.py')
    results=[]
    with environment({'RE_PKI_DIR':str(output/'pki')}):
        pki.init()
        for name,role in [('utility','server'),('consumer','client')]:pki.issue(name,role,[],['127.0.0.1'] if role=='server' else [],None)
        server,client=pki.paths('utility'),pki.paths('consumer');sp,cp=pin(server['cert']),pin(client['cert'])
        clock=int(time.time()*1000)
        variants=[('charge-over',{'storagePowerKw':'-4.000001'},0,False),('discharge-ceiling-outside-step',{'storagePowerKw':'4'},0,False),
                  ('discharge-over',{'storagePowerKw':'4.000001'},0,False),('step-substitution',{'storagePowerKw':'-0.999999'},0,False),
                  ('import-target-over',{'utilityPccTargetKw':'6.000001'},0,False),('export-target-over',{'utilityPccTargetKw':'-2.000001'},0,False),
                  ('changed-state',{'stateSHA256':'e'*64},0,False),('changed-scenario',{'scenarioSHA256':'e'*64},0,False),
                  ('changed-journal',{'journalSHA256':'e'*64},0,False),('extra-load',{'otherDemandKw':'1.1'},0,False),
                  ('utility-age-at-boundary',{},MAX_AGE_MS,True),('utility-age-over-boundary',{},MAX_AGE_MS+1,False),
                  ('utility-future',{},-1,False),('nominal-charge-ceiling',{},0,True)]
        for index,(name,changes,age,allowed) in enumerate(variants):
            source=UtilityRequestSource.create(output/('utility-'+str(index)),sp,'b'*64)
            before=source.inspect();body=statement('b'*64,'c'*64,'d'*64,0,clock);body.update(changes)
            received,served=pair(context(tls,server,True),context(tls,client),sp,cp,lambda:sign(body,server['key']))
            if not served['readServed'] or served['writeApplied']:raise ValueError('Utility TLS exchange differs')
            try:receipt=source.consume(received['evidence'],Path(server['cert']).read_text(),'c'*64,'d'*64,0,clock+age)
            except ValueError as error:
                if allowed:raise
                if source.inspect()!=before:raise ValueError('Refused utility packet mutated durable intake')
                disposition='REFUSED';reason=str(error)
            else:
                if not allowed or source.inspect()['nextStep']!=1 or receipt['operationallyAuthorized'] is not False:raise ValueError('Utility boundary verdict differs')
                disposition='CONSUMED_NOT_DISPATCHED';reason=None
            results.append({'id':'utility-'+name,'result':'PASS','layer':'ACTUAL_MTLS_SIGNED_DURABLE_UTILITY_INTAKE_NOT_PLANT_COMMIT',
                            'disposition':disposition,'refusal':reason,'adapterCalls':0,'transport':{'client':received['transport'],'server':served['transport']}})
    return results


def run(output,ci_root=None,localai_root=None):
    output=Path(output).absolute()
    if any((p/'.git').exists() for p in [output,*output.parents]):raise ValueError('Private external evidence directory required')
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    paths=[Path(__file__),ROOT/'tools/screen_storage_proposal.mjs',ROOT/'tools/ac01_dispatch.py',ROOT/'assets/storage-proposal-screen.json',ROOT/'assets/generic-storage-screen-profile.json',ROOT/'assets/ac01-dispatch-scenario.json']
    paths += [ROOT/'tools'/n for n in ['ac01_utility_source.py','simulator_evidence.py','utility_tls_peer.py','run_sunspec_peer_probe.py']]
    pins={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    external_pins={} if ci_root is None else {str(p):digest(p) for p in [ci_root/'scripts/lib/re_pki.py',localai_root/'services/api/core/lane_tls.py']}
    results=screens()+scoped_profiles(output)
    if ci_root is not None and localai_root is not None:results+=utility_boundaries(output,ci_root,localai_root)
    if any(digest(Path(name))!=sha for name,sha in external_pins.items()):raise ValueError('Transport source changed during boundary execution')
    if any(digest(ROOT/name)!=sha for name,sha in pins.items()):raise ValueError('Source changed during boundary execution')
    value={'kind':'R01_C02_SUPPORTING_BOUNDARY_EVIDENCE_NOT_COMPLETE_PATH','result':'PASS','condition':'R01-C02','conditionDisposition':'OPEN_REVIEW_AND_COMPLETE_PATH_EVIDENCE_REQUIRED','results':results,'sourceSHA256':pins,'externalSourceSHA256':external_pins,
           'completeCaseExecuted':False,'fullAcceptanceCasesRun':0,'domainAdmission':False,'operationallyAuthorized':False,
           'remaining':['Join these screened and pre-native scope refusals to fresh native signed utility/Source/authorization/commit/readback evidence.','Qualify reserve/capacity and changed-input refusals on the selected complete-case path; do not substitute a screen-only test.','Review and explicitly disposition R01-C02; no automatic closure or derating policy.']}
    (output/'report.json').write_text(json.dumps(value,indent=2)+'\n');return value

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args();r=run(a.output,a.ci_root,a.localai_root);print(json.dumps({'result':r['result'],'supportingChecks':len(r['results']),'completeCaseExecuted':False}))
