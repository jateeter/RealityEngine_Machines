"""Reproduce a narrow independent synthetic steady-state observation oracle."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render(root):
    points=json.loads((root/'assets/bedes-electrical-binding.json').read_text())
    expected=[('A','TOTAL_AC_CURRENT','A','12','13'),('PhV','AVERAGE_ACTIVE_PHASE_LINE_NEUTRAL','V','228','232'),('PPV','AVERAGE_ACTIVE_PHASE_LINE_LINE','V','397','403'),('Hz','AC_FREQUENCY','Hz','59.9','60.1')]
    rules=[]
    if len(points['points'])!=len(expected):raise ValueError('Unexpected oracle point inventory')
    for point,(name,aspect,unit,low,high) in zip(points['points'],expected):
        if point['point']['definition']['name']!=name or point['aspect']!=aspect or point['unit']!=unit:raise ValueError('Oracle point semantics drift')
        rules.append({'pointName':name,'aspect':aspect,'unit':unit,'minimum':low,'maximum':high})
    return {'schemaVersion':'1.0.0','kind':'INDEPENDENT_SYNTHETIC_OBSERVATION_ORACLE','scenarioId':'steady-pcc-electrical-fixture-v1',
        'authority':'TEST_SCENARIO_EXPECTATIONS_NOT_ENGINEERING_OR_PROTECTION_LIMITS','meterAssetId':'fixture.meter','functionProjectionId':'projection.fixture.meter.Meter','boundaryId':'FACILITY_PCC',
        'bindingProfileSHA256':hashlib.sha256((root/'assets/bedes-electrical-binding.json').read_bytes()).hexdigest(),'rules':rules,
        'signerMayOverride':False,'physicalTruthVerified':False,'controlAction':'DENY','behavioralCasesRun':0}
def check(root):
    try:return [] if json.loads((root/'assets/independent-observation-oracle.json').read_text())==render(root) else ['Independent observation oracle drift']
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:(ROOT/'assets/independent-observation-oracle.json').write_text(json.dumps(render(ROOT),indent=2)+'\n')
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
