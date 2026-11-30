"""Reproduce the draft BEDES electricity interval binding, without operating authority."""
import argparse
import hashlib
import json
from pathlib import Path
from build_bedes_power_binding import obj, const, encoded
ROOT=Path(__file__).resolve().parents[1]
IDS={'resourceTerm':'ecaea4e4-495f-40c0-985a-de04a668c3bd','resourceOption':'4ff6a8b1-b171-4711-b104-70019401d11d','valueTerm':'8abec35e-27f4-4141-9106-90c31f9b661e','unitTerm':'10645e3b-270a-4251-8153-36017540d539','unitOption':'f3c85e4a-6464-455d-85b9-cbe2ea72c536','startTerm':'df59ad05-ee78-42af-857b-b3361737d582','endTerm':'5a6b21fb-a7ed-4d12-bfbb-db62e93b41f8'}
def digest(b):return hashlib.sha256(b).hexdigest()
def render(root):
    audit=(root/'assets/bedes-attribute-map.json').read_bytes();a=json.loads(audit)
    for name,key in [('Resource','resourceTerm'),('Resource Value','valueTerm'),('Unit Of Measure','unitTerm'),('Interval Start DateTime','startTerm'),('Interval End Date Time','endTerm')]:
        if sum(t['name']==name and t['uuid']==IDS[key] for t in a['selectedTerms'])!=1:raise ValueError('BEDES energy term mismatch')
    for term,value,key in [('Resource','Electricity','resourceOption'),('Unit Of Measure','Wh','unitOption')]:
        if sum(o['term']==term and o['value']==value and o['uuid']==IDS[key] for o in a['selectedListOptions'])!=1:raise ValueError('BEDES energy option mismatch')
    if a['sources']['bedesVersion']!='2.5' or a['sources']['buildingSyncVersion']!='2.7.0':raise ValueError('BEDES cohort mismatch')
    text={'type':'string','minLength':1,'maxLength':256};sha={'type':'string','pattern':'^[0-9a-f]{64}$'}
    stamp={'type':'string','format':'date-time','pattern':r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$'}
    value={'type':['string','null'],'pattern':r'^(0|[1-9]\d*)(\.\d+)?$'}
    properties={'schemaVersion':const('1.0.0'),'kind':const('SYNTHETIC_BEDES_ELECTRICITY_INTERVAL'),
        'sourceProjection':{'enum':['assets/function-bindings/generic.json','assets/function-bindings/ref01_connected.json']},'sourceProjectionSHA256':sha,
        'bedesAuditSHA256':sha,'bindingProfileSHA256':sha,'meterAssetId':text,'functionProjectionId':text,'boundaryId':const('FACILITY_PCC'),
        'sourceIdentity':obj({'sourceSystemId':text,'namespaceUri':{'type':'string','format':'uri','maxLength':256},'identifier':text}),
        'counterEpochId':text,'intervalStart':stamp,'intervalEnd':stamp,'evaluationAt':stamp,'durationMs':{'type':'integer','minimum':1,'maximum':86400000},
        'bedesIdentifiers':obj({k:const(v) for k,v in IDS.items()}),'resource':const('Electricity'),'unit':const('Wh'),
        'directionConvention':const('PROJECT_PCC_IMPORT_EXPORT_NOT_BEDES_FORWARD_REVERSE'),'importedWh':value,'exportedWh':value,
        'dataEligible':{'type':'boolean'},'reasons':{'type':'array','maxItems':16,'uniqueItems':True,'items':text},
        'opcuaDIFacet':obj({'sourceClassId':text,'sourceIsAbstract':const(True),'runtimeNodeInstantiation':const(False)}),
        'sourceEvidence':obj({'kind':const('OFFLINE_SUNSPEC_COUNTER_DIFFERENCE'),'modelId':const(203),'modelSourceSHA256':sha,'startBlockSHA256':sha,'endBlockSHA256':sha}),
        'carbonIntensity':const(None),'carbonStatus':const('NOT_COMPUTED_NO_EMISSIONS_FACTOR'),'sourceAuthenticated':const(False),
        'nativeSourceWritten':const(False),'normativePropertyEquivalence':const(False),'simulationOnly':const(True),'controlAction':const('DENY'),'behavioralCasesRun':const(0)}
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:realityengine:energy:bedes-electricity-interval:1.0.0',**obj(properties)}
    schema['allOf']=[{'if':{'properties':{'dataEligible':const(True)},'required':['dataEligible']},'then':{'properties':{'importedWh':{'type':'string'},'exportedWh':{'type':'string'},'reasons':{'type':'array','maxItems':0}}},'else':{'properties':{'importedWh':const(None),'exportedWh':const(None),'reasons':{'type':'array','minItems':1}}}}]
    pins=['assets/bedes-attribute-map.json','assets/meter-energy-profile.json','assets/bedes-energy-interval.schema.json']
    profile={'schemaVersion':'1.0.0','kind':'DRAFT_BEDES_ELECTRICITY_INTERVAL_BINDING','bedesVersion':'2.5','buildingSyncVersion':'2.7.0','ids':IDS,
        'pins':{p:digest(encoded(schema) if p.endswith('.schema.json') else (root/p).read_bytes()) for p in pins},
        'resource':'Electricity','unit':'Wh','directionConvention':'PROJECT_PCC_IMPORT_EXPORT_NOT_BEDES_FORWARD_REVERSE','sourceAuthenticated':False,'controlAction':'DENY','behavioralCasesRun':0}
    return {'bedes-energy-interval.schema.json':schema,'bedes-energy-binding.json':profile}
def check(root):
    try:return [name+' drift' for name,d in render(root).items() if json.loads((root/'assets'/name).read_text())!=d]
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for n,d in render(ROOT).items():(ROOT/'assets'/n).write_bytes(encoded(d))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
