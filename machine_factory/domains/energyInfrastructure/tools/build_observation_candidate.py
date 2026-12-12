"""Reproduce the first factory-only observation classifier; no runtime admission."""
import argparse
from itertools import product
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ID='ENI_EXT_ObservationQualification'
STATES=['UNKNOWN','HOLD','ELIGIBLE']
def rows():
    result=[]
    for points in product(STATES,repeat=4):
        for verified in [False,True]:
            if not verified and 'ELIGIBLE' in points:continue
            aggregate='UNKNOWN' if 'UNKNOWN' in points else 'HOLD' if 'HOLD' in points else 'ELIGIBLE'
            vector=[]
            for state in [*points,aggregate]:vector.extend(int(state==s) for s in STATES)
            vector.extend([int(not verified),int(verified)]);vector.extend([0]*15)
            output=[int(aggregate==s) for s in STATES]+[0]*13
            result.append({'points':list(points),'verified':verified,'aggregate':aggregate,'vector':vector,'output':output})
    return result

def render(root):
    decision=json.loads((root/'identity-decision.json').read_text());band=decision['nativeAllocation'];start=band['offset']+band['seedBlockCount']*band['blockLength']
    if band['status']!='FACTORY_PLAN_NOT_ACTIVE_RESERVATION' or band['seedBlockCount']!=187 or band['blockLength']!=64:raise ValueError('Candidate allocation scope drift')
    sequences=[];inputs=[]
    for i,row in enumerate(rows()):
        sid=f'eni-observation-{i:03d}';label=row['aggregate']+' / '+','.join(row['points'])+' / '+('VERIFIED' if row['verified'] else 'UNVERIFIED')
        sequences.append({'id':sid,'name':label,'events':[{'id':sid+'-event','isInitial':True,'elements':[{'value':v,'threshold':0.5} for v in row['vector']],
            'outputEvents':[{'id':sid+'-output','vector':row['output'],'metadata':{'classification':row['aggregate'],'operatingAuthority':'DENY'}}]}]})
        inputs.append({'name':sid+'-input','events':[row['vector']],'metadata':{'expectedOutputCount':1,'expectedOutputVector':str(row['output']).replace(' ',''),'scenario':label}})
    return {'version':'1.0.0','machine':{'id':ID,'name':'Energy Infrastructure Observation Qualification','description':'Factory-only exact binary observation-status classifier. Outputs UNKNOWN, HOLD or eligible simulation data; never operating permission.',
        'metadata':{'category':'energy-infrastructure','author':'Reality Engine','operationalFocus':'Observation data qualification only','cloneable':False,'machineClass':'signal-monitor','governance':{'schemaVersion':'1.0.0','ownerTeam':'UNASSIGNED_FACTORY_REVIEW','runbook':'assets/observation-candidate-machine.md','escalationPolicy':'NO_DISPATCH_FACTORY_ONLY','sla':{},'notes':'Factory data classifier only; no production owner, SLA, dispatch or admission is asserted.'},'triggerConfig':{'processId':ID,'processName':'Factory observation data classification','rules':[{'sequenceId':seq['id'],'outputMatches':row['output'],'ragStatusCode':{'UNKNOWN':'RED','HOLD':'AMBER','ELIGIBLE':'GREEN'}[row['aggregate']],'processStatus':'data-'+row['aggregate'].lower(),'description':'Data eligibility classification only; no operating permission or dispatch.'} for seq,row in zip(sequences,rows())]},'factoryStatus':'DRAFT_NOT_ADMITTED','simulationOnly':True,'controlAction':'DENY',
            'tagging':{'schemaVersion':'1.0.0','managedBy':'energy-infrastructure-factory','primaryDomain':'energy-infrastructure','machineCode':ID,'family':'observation-qualification','tags':['simulation-only','data-qualification']},
            'inputSemantics':['Four one-hot UNKNOWN/HOLD/ELIGIBLE point groups','Aggregate UNKNOWN/HOLD/ELIGIBLE group','Simulator signature UNVERIFIED/VERIFIED group','15 reserved zero cells'],
            'outputSemantics':'16 cells: UNKNOWN, HOLD, ELIGIBLE_SIMULATION_DATA, then 13 reserved zeros. No command/agent output.',
            'sourceBindingContract':'assets/observation-source-bindings.json','regionReservationActive':False,'runtimeAdmissionPerformed':False,'behavioralCasesRun':0},
        'arbiterRule':'PASSTHROUGH','latchedOutput':False,'perceptualMapping':{'input':{'offset':start,'length':32},'output':{'offset':start+32,'length':16},'bitsPerElement':1},'sequences':sequences,'inputSequences':inputs}}
def check(root):
    try:
        target=root/'candidate-machines'/(ID+'.json')
        return [] if json.loads(target.read_text())==render(root) else ['Observation candidate machine drift']
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        target=ROOT/'candidate-machines'/(ID+'.json');target.parent.mkdir(exist_ok=True);target.write_text(json.dumps(render(ROOT),indent=2)+'\n')
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','patterns':len(rows()),'errors':errors}));raise SystemExit(bool(errors))
