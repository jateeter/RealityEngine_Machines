#!/usr/bin/env python3
"""TEST_ONLY live acquisition to offline factory candidate classification, no engine write."""
import argparse
import json
from pathlib import Path
from build_observation_candidate import ROOT,ID
from run_observation_source_probe import run as source_probe
from verify_observation_candidate import verify

def run(ci_root,localai_root,manager_root):
    verified=verify(ROOT);observed=source_probe(ci_root,localai_root,manager_root)
    machine=json.loads((ROOT/'candidate-machines'/(ID+'.json')).read_text())['machine']
    mapping={tuple(e['value'] for e in s['events'][0]['elements']):s['events'][0]['outputEvents'][0]['vector'] for s in machine['sequences']}
    normal=mapping.get(tuple(observed['normalVector']));held=mapping.get(tuple(observed['heldVector']))
    if normal!=[0,0,1]+[0]*13 or held!=[0,1,0]+[0]*13:raise ValueError('Live observation/native draft/candidate classification mismatch')
    return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_OBSERVATION_CANDIDATE_PROBE','result':'PASS','transport':observed['transport'],'candidateMachineId':ID,
        'inputRegion':machine['perceptualMapping']['input'],'outputRegion':machine['perceptualMapping']['output'],'normalCandidateOutput':normal,'heldCandidateOutput':held,
        'inactiveBodiesNormalized':observed['inactiveBodiesNormalized'],'binaryInputsChecked':verified['binaryInputsChecked'],'matchingPatterns':verified['matchingPatterns'],
        'candidateMachineAuthored':True,'runtimeExecutionVerified':False,'nativeRuntimeSourceRegistrationPerformed':False,'reservationActive':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);p.add_argument('--manager-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve(),a.manager_root.resolve()),indent=2))
