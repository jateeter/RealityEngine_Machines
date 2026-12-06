"""Independent exact-decimal fixture screen, never a physical truth or safety oracle."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from build_observation_oracle import render
ROOT=Path(__file__).resolve().parents[1]

def screen(observations,root=ROOT,*,reading_profile='DEFAULT'):
    if reading_profile=='REF01_COUPLED':
        from build_coupled_observation_oracle import render as selected_render
        path='assets/coupled-observation-oracle.json'
    elif reading_profile in ('DEFAULT','REF01_STORAGE'):
        selected_render=render;path='assets/independent-observation-oracle.json'
    else:raise ValueError('Unknown independent reading profile')
    raw=(root/path).read_bytes();profile=json.loads(raw)
    if profile!=selected_render(root):raise ValueError('Independent observation oracle/profile drift')
    # The caller first runs the strict source-bound BEDES decoder. Recheck context at this boundary.
    if (observations.get('kind')!='SYNTHETIC_BEDES_ELECTRICAL_OBSERVATIONS' or observations.get('meterAssetId')!=profile['meterAssetId'] or observations.get('functionProjectionId')!=profile['functionProjectionId'] or observations.get('boundaryId')!=profile['boundaryId'] or observations.get('bindingProfileSHA256')!=profile['bindingProfileSHA256'] or observations.get('simulationOnly') is not True or observations.get('controlAction')!='DENY' or observations.get('nativeSourceWritten') is not False):raise ValueError('Oracle asset/context binding mismatch')
    items=observations.get('observations')
    if not isinstance(items,list) or len(items)!=len(profile['rules']):raise ValueError('Oracle point inventory mismatch')
    result=deepcopy(observations);findings=[]
    for value,rule in zip(result['observations'],profile['rules']):
        if any(value.get(k)!=rule[k] for k in ['pointName','aspect','unit']):raise ValueError('Oracle point identity/reference mismatch')
        if value.get('dataEligible') is not True:
            findings.append({'pointName':rule['pointName'],'reason':'INPUT_NOT_ELIGIBLE'});continue
        text=value.get('value')
        if not isinstance(text,str) or len(text)>64 or not re.fullmatch(r'-?(0|[1-9]\d*)(\.\d+)?',text):raise ValueError('Oracle expects bounded exact decimal')
        if not Decimal(rule['minimum'])<=Decimal(text)<=Decimal(rule['maximum']):
            value['value']=None;value['dataEligible']=False
            value['reasons']=[*value['reasons'],'OUTSIDE_SYNTHETIC_SCENARIO_RANGE']
            findings.append({'pointName':rule['pointName'],'reason':'OUTSIDE_SYNTHETIC_SCENARIO_RANGE'})
    result['allDataEligible']=all(p['dataEligible'] for p in result['observations'])
    return result,{'schemaVersion':'1.0.0','kind':'INDEPENDENT_SYNTHETIC_OBSERVATION_SCREEN','scenarioId':profile['scenarioId'],'profileSHA256':hashlib.sha256(raw).hexdigest(),
        'disposition':'PASS_WITHIN_FIXTURE_RANGES' if not findings else 'HOLD','findings':findings,'signerMayOverride':False,'physicalTruthVerified':False,'controlAction':'DENY','behavioralCasesRun':0}
