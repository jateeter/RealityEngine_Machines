"""Pure inactive Source snapshots; no registration, activation or vector writes."""
import hashlib
import json
from pathlib import Path
from build_observation_sources import render
ROOT=Path(__file__).resolve().parents[1]

def draft(observations,verified,plausibility,root=ROOT,*,reading_profile='DEFAULT'):
    raw=(root/'assets/observation-source-bindings.json').read_bytes();profile=json.loads(raw)
    if profile!=render(root):raise ValueError('Observation Source binding/allocation drift')
    if type(verified) is not bool or observations.get('simulationOnly') is not True or observations.get('nativeSourceWritten') is not False or observations.get('controlAction')!='DENY' or observations.get('meterAssetId')!='fixture.meter' or observations.get('boundaryId')!='FACILITY_PCC' or observations.get('functionProjectionId')!='projection.fixture.meter.Meter':raise ValueError('Source draft observation scope mismatch')
    oracle_sha=profile['oracleSHA256']
    if reading_profile=='REF01_COUPLED':
        from build_coupled_observation_oracle import render as coupled_render
        oracle=(root/'assets/coupled-observation-oracle.json').read_bytes()
        if json.loads(oracle)!=coupled_render(root):raise ValueError('Coupled Source oracle drift')
        oracle_sha=hashlib.sha256(oracle).hexdigest()
    elif reading_profile not in ('DEFAULT','REF01_STORAGE'):raise ValueError('Unknown Source oracle selection')
    if plausibility.get('kind')!='INDEPENDENT_SYNTHETIC_OBSERVATION_SCREEN' or plausibility.get('profileSHA256')!=oracle_sha or plausibility.get('controlAction')!='DENY' or plausibility.get('physicalTruthVerified') is not False:raise ValueError('Source draft oracle binding mismatch')
    points=observations.get('observations')
    if not isinstance(points,list) or [p.get('pointName') for p in points]!=['A','PhV','PPV','Hz']:raise ValueError('Source draft point inventory mismatch')
    states={}
    unknown={'SOURCE_QUALITY_NOT_GOOD','POINT_NOT_IMPLEMENTED','SCALE_NOT_IMPLEMENTED'}
    for p in points:
        if p.get('dataEligible') is True:
            if not verified or p.get('value') is None or p.get('reasons') or observations.get('sourceQuality')!='GOOD':raise ValueError('Unqualified Source predicate promotion')
            state='ELIGIBLE'
        else:
            if p.get('dataEligible') is not False or p.get('value') is not None or not p.get('reasons'):raise ValueError('Contradictory held Source observation')
            state='UNKNOWN' if unknown.intersection(p['reasons']) else 'HOLD'
        states[p['pointName']]=state
    aggregate='UNKNOWN' if 'UNKNOWN' in states.values() else 'HOLD' if 'HOLD' in states.values() else 'ELIGIBLE'
    if observations.get('allDataEligible')!=(aggregate=='ELIGIBLE') or (aggregate=='ELIGIBLE' and plausibility.get('disposition')!='PASS_WITHIN_FIXTURE_RANGES') or (aggregate!='ELIGIBLE' and plausibility.get('disposition')!='HOLD'):raise ValueError('Source draft aggregate/oracle mismatch')
    states.update(aggregate=aggregate,signature='VERIFIED' if verified else 'UNVERIFIED');vector=[0]*32;bodies=[]
    for entry in profile['entries']:
        group=entry['pointName'] or entry['predicate'].split('.')[0];bit=int(states[group]==entry['state']);vector[entry['index']]=bit
        bodies.append({'id':entry['sourceId'],'name':entry['sourceId'],'type':'simulated','region':{'offset':entry['offset'],'length':1},'active':False,'pattern':'constant','frequency':1,'amplitude':0,'dcOffset':bit})
    return {'schemaVersion':'1.0.0','kind':'INACTIVE_UNRESERVED_NATIVE_SOURCE_DRAFT','bindingProfileSHA256':hashlib.sha256(raw).hexdigest(),'candidateMachineId':profile['candidateMachineId'],'inputRegion':profile['inputRegion'],'states':states,'vector':vector,'sourceBodies':bodies,
        'sourceKind':'simulated','sourceKindsVersion':2,'candidateMachineAuthored':profile['candidateMachineAuthored'],'candidateMachineSHA256':profile['candidateMachineSHA256'],'reservationActive':False,'activationAllowed':False,'nativeSourceWritten':False,'snapshotOnlyNoTTL':True,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}
