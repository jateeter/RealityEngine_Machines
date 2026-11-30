#!/usr/bin/env python3
"""TEST_ONLY live observation -> inactive native bodies -> actual TS create normalizer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from run_observation_oracle_probe import run as oracle_probe

def normalize(bodies,manager_root):
    module=manager_root/'perception-engine/backend/src/sourceCreateBody.ts'
    code="import fs from 'node:fs';import {pathToFileURL} from 'node:url';const {normalizeCreateBody}=await import(pathToFileURL(process.argv[1]).href);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(normalizeCreateBody)));"
    child=subprocess.run(['node','--input-type=module','-e',code,str(module)],input=json.dumps(bodies),text=True,capture_output=True,timeout=30,check=True)
    normalized=json.loads(child.stdout)
    if normalized!=bodies or any(b['active'] is not False for b in normalized):raise ValueError('Native Source body normalization mismatch')
    return hashlib.sha256(module.read_bytes()).hexdigest()

def run(ci_root,localai_root,manager_root):
    result=oracle_probe(ci_root,localai_root);good,bad=result['normalSourceDraft'],result['heldSourceDraft']
    for value in [good,bad]:
        if value['activationAllowed'] or value['reservationActive'] or value['nativeSourceWritten'] or len(value['vector'])!=32:raise ValueError('Source draft scope changed')
    if good['states']['aggregate']!='ELIGIBLE' or bad['states']['aggregate']!='HOLD' or bad['states']['PhV']!='HOLD':raise ValueError('Source draft disposition mismatch')
    sha=normalize(good['sourceBodies']+bad['sourceBodies'],manager_root)
    return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_INACTIVE_SOURCE_DRAFT_PROBE','result':'PASS','transport':result['transport'],'inputRegion':good['inputRegion'],'candidateMachineId':good['candidateMachineId'],
        'normalStates':good['states'],'heldStates':bad['states'],'normalVector':good['vector'],'heldVector':bad['vector'],'inactiveBodiesNormalized':len(good['sourceBodies'])+len(bad['sourceBodies']),
        'managerCreateBodyModuleSHA256':sha,'nativeRuntimeSourceRegistrationPerformed':False,'activationAllowed':False,'reservationActive':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);p.add_argument('--manager-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve(),a.manager_root.resolve()),indent=2))
