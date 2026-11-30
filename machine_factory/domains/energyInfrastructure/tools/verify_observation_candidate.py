"""Schema and exact binary truth-table checks; not native runtime acceptance."""
import importlib.util
from itertools import product
import json
from pathlib import Path
import subprocess
from build_observation_candidate import ROOT,ID,check

def expected(vector):
    if not isinstance(vector,list) or len(vector)!=32 or any(type(v) is not int or v not in [0,1] for v in vector) or any(vector[17:]):return None
    groups=[vector[i:i+3] for i in range(0,15,3)]
    if any(sum(g)!=1 for g in groups) or sum(vector[15:17])!=1:return None
    states=[g.index(1) for g in groups];aggregate=0 if 0 in states[:4] else 1 if 1 in states[:4] else 2
    if states[4]!=aggregate or (vector[15] and 2 in states[:4]):return None
    return [int(aggregate==i) for i in range(3)]+[0]*13

def schema_check(root=ROOT):
    repo=root.parents[2]
    code="import fs from 'node:fs';import path from 'node:path';import Ajv from 'ajv/dist/2020.js';import formats from 'ajv-formats';const ajv=new Ajv({strict:false,allErrors:true,allowUnionTypes:true});formats(ajv);for(const n of fs.readdirSync('schemas').filter(n=>n.endsWith('.schema.json')))ajv.addSchema(JSON.parse(fs.readFileSync(path.join('schemas',n))));const v=ajv.getSchema('https://realityengine.example.org/schemas/machine.schema.json');const ok=v(JSON.parse(fs.readFileSync(process.argv[1])));console.log(JSON.stringify({valid:ok,errors:v.errors}));if(!ok)process.exitCode=1;"
    child=subprocess.run(['node','--input-type=module','-e',code,str(root/'candidate-machines'/(ID+'.json'))],cwd=repo,capture_output=True,text=True,timeout=30)
    if child.returncode:raise ValueError('Candidate rejected by canonical machine schema: '+child.stdout[:2000])

def verify(root=ROOT):
    errors=check(root)
    if errors:raise ValueError('; '.join(errors))
    schema_check(root);repo=root.parents[2]
    spec=importlib.util.spec_from_file_location('candidate_ces_rule',repo/'scripts/check-one-ces-one-pattern.py');owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
    if owner.violations(root/'candidate-machines'):raise ValueError('Candidate violates one-CES/one-pattern rule')
    machine=json.loads((root/'candidate-machines'/(ID+'.json')).read_text())['machine'];mapping={tuple(s['events'][0]['elements'][i]['value'] for i in range(32)):s['events'][0]['outputEvents'][0]['vector'] for s in machine['sequences']}
    if len(mapping)!=97:raise ValueError('Candidate patterns are not unique/complete')
    accepted=0
    for bits in product([0,1],repeat=17):
        vector=list(bits)+[0]*15;want=expected(vector);actual=mapping.get(tuple(vector))
        if actual!=want:raise ValueError('Candidate binary truth table mismatch')
        accepted+=want is not None
    return {'result':'PASS','verificationType':'SCHEMA_AND_EXACT_BINARY_TRUTH_TABLE_ONLY','binaryInputsChecked':2**17,'matchingPatterns':accepted,'candidateMachineAuthored':True,'runtimeExecutionVerified':False,'domainAdmissionPerformed':False,'behavioralCasesRun':0}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
