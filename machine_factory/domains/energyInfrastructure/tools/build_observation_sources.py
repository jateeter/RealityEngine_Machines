"""Reproduce inactive native Source bindings in an unreserved factory extension block."""
import argparse
import hashlib
import json
from pathlib import Path
from build_identity_plan import current_occupancy
ROOT=Path(__file__).resolve().parents[1]
def render(root):
    decision=json.loads((root/'identity-decision.json').read_text());band=decision['nativeAllocation'];repo=root.parents[2]
    if decision['canonicalDomain']!='energy-infrastructure' or decision['candidateMachinesAuthored'] is not True or band['status']!='FACTORY_PLAN_NOT_ACTIVE_RESERVATION' or band['blockLength']!=64 or band['seedBlockCount']!=187 or band['extensionBlockCount']<1:raise ValueError('Native Source factory allocation scope drift')
    for rel in ['domains/domain-manifest.json','domains/domain-registry.json']:
        if decision['canonicalDomain'] in json.loads((repo/rel).read_text()).get('domains',{}):raise ValueError('Domain already declared; reviewed Source activation contract required')
    block={'offset':band['offset']+band['seedBlockCount']*band['blockLength'],'length':band['blockLength']}
    layout=band['blockLayout']['input'];region={'offset':block['offset']+layout['relativeOffset'],'length':layout['length']}
    if block['offset']+block['length']>band['offset']+band['length'] or layout['relativeOffset']!=0 or region['length']!=32:raise ValueError('Unexpected Source input width')
    occupancy=current_occupancy(repo,root,decision['canonicalDomain'])
    if decision['codePrefix'].casefold() in {p.casefold() for p in occupancy['existing_prefixes']}:raise ValueError('Candidate observation code-prefix collision')
    for offset,length in occupancy['occupied']:
        if block['offset']<offset+length and offset<block['offset']+block['length']:raise ValueError('Candidate observation Source block collision')
    if 'eni_ext_observationqualification' in {s.casefold() for s in occupancy['existing_stems']}:raise ValueError('Candidate observation identity collision')
    from build_observation_candidate import ID,render as candidate_render
    paths=list((root/'candidate-machines').glob('*.json'))
    if len(paths)!=1 or paths[0].stem!=ID or json.loads(paths[0].read_text())!=candidate_render(root):raise ValueError('Unreviewed candidate machine/source binding drift')
    kinds_path=repo/'schemas/source-kinds/re-source-kinds-2.json';kinds=json.loads(kinds_path.read_text())
    if kinds['version']!=2 or not any(k['kind']=='simulated' and k['class']=='measured' for k in kinds['kinds']):raise ValueError('Native Source taxonomy mismatch')
    entries=[]
    for name in ['A','PhV','PPV','Hz']:
        for state in ['UNKNOWN','HOLD','ELIGIBLE']:entries.append({'index':len(entries),'predicate':name+'.'+state,'pointName':name,'state':state})
    for state in ['UNKNOWN','HOLD','ELIGIBLE']:entries.append({'index':len(entries),'predicate':'aggregate.'+state,'pointName':None,'state':state})
    for state in ['UNVERIFIED','VERIFIED']:entries.append({'index':len(entries),'predicate':'signature.'+state,'pointName':None,'state':state})
    for e in entries:e.update(offset=region['offset']+e['index'],sourceId='energy-infrastructure.observation.'+e['predicate'])
    return {'schemaVersion':'1.0.0','kind':'FACTORY_INACTIVE_OBSERVATION_SOURCE_BINDINGS','canonicalDomain':decision['canonicalDomain'],'candidateMachineId':'ENI_EXT_ObservationQualification','candidateMachineAuthored':True,'candidateMachineSHA256':hashlib.sha256(paths[0].read_bytes()).hexdigest(),
        'extensionBlockIndex':band['seedBlockCount'],'block':block,'inputRegion':region,'entries':entries,'reservedZeroIndices':list(range(len(entries),32)),
        'identityDecisionSHA256':hashlib.sha256((root/'identity-decision.json').read_bytes()).hexdigest(),'oracleSHA256':hashlib.sha256((root/'assets/independent-observation-oracle.json').read_bytes()).hexdigest(),
        'reservationActive':False,'nativeSourceKind':'simulated','sourceKindsVersion':2,'sourceKindsSHA256':hashlib.sha256(kinds_path.read_bytes()).hexdigest(),'active':False,'nativeSourceWritten':False,'controlAction':'DENY','behavioralCasesRun':0}
def check(root):
    try:return [] if json.loads((root/'assets/observation-source-bindings.json').read_text())==render(root) else ['Observation Source bindings drift']
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:(ROOT/'assets/observation-source-bindings.json').write_text(json.dumps(render(ROOT),indent=2)+'\n')
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
