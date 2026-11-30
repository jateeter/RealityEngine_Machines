"""Reproduce selected SunSpec 203 electrical point/BEDES bindings and fixtures."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from build_bedes_power_binding import obj, const, encoded
ROOT=Path(__file__).resolve().parents[1]
POINTS=[('A','A_SF','Current','A','TOTAL_AC_CURRENT'),('PhV','V_SF','Voltage','V','AVERAGE_ACTIVE_PHASE_LINE_NEUTRAL'),('PPV','V_SF','Voltage','V','AVERAGE_ACTIVE_PHASE_LINE_LINE'),('Hz','Hz_SF','Frequency','Hz','AC_FREQUENCY')]
def digest(b):return hashlib.sha256(b).hexdigest()
def render(root):
    source='intake/public-models/sunspec/model_203.json';raw=(root/source).read_bytes();model=json.loads(raw)
    receipt=json.loads((root/'assets/source-receipt.json').read_text())
    if next(f['sha256'] for f in receipt['files'] if f['path']==source)!=digest(raw):raise ValueError('Electrical source receipt mismatch')
    audit=(root/'assets/bedes-attribute-map.json').read_bytes();a=json.loads(audit)
    if a['sources']['bedesVersion']!='2.5' or a['sources']['buildingSyncVersion']!='2.7.0':raise ValueError('Electrical BEDES cohort mismatch')
    terms={t['name']:t['uuid'] for t in a['selectedTerms']};options={(o['term'],o['value']):o['uuid'] for o in a['selectedListOptions']}
    expected={'Power Metric':'a822fb91-96bd-42b5-bc5d-e8f1548dab22','Power Metric Value':'5d82db1b-f138-4a97-9387-e507a1d5f557','Unit Of Measure':'10645e3b-270a-4251-8153-36017540d539'}
    if any(terms.get(k)!=v for k,v in expected.items()):raise ValueError('Electrical BEDES term mismatch')
    expected_options={('Power Metric','Current'):'c7daa4fc-1cc8-4693-914a-029df95326e4',('Power Metric','Voltage'):'2adf1c31-a13e-4339-8436-ceb3f3878585',('Power Metric','Frequency'):'d420f5eb-54f8-4a4f-8d5e-63890090109e',('Unit Of Measure','A'):'01a1dd66-ce54-4fad-abf0-c49909cc898f',('Unit Of Measure','V'):'c86be34c-084a-4972-8b0a-977bf3175db8',('Unit Of Measure','Hz'):'587f4d71-c6ed-4436-a492-91ce0be79267'}
    if any(options.get(k)!=v for k,v in expected_options.items()):raise ValueError('Electrical BEDES option mismatch')
    points={};count=0
    for i,p in enumerate(model['group']['points']):points[p['name']]={'offset':count,'pointer':f'/group/points/{i}','definition':p};count+=p['size']
    selections=[]
    for name,sf,metric,unit,aspect in POINTS:
        point,scale=points[name],points[sf]
        if point['definition']['type']!='int16' or point['definition']['size']!=1 or point['definition']['units']!=unit or point['definition']['sf']!=sf or scale['definition']['type']!='sunssf' or scale['definition']['size']!=1:raise ValueError('Unsupported electrical point definition')
        selections.append({'point':point,'scale':scale,'metric':metric,'unit':unit,'aspect':aspect,'ids':{'metricTerm':terms['Power Metric'],'metricOption':options['Power Metric',metric],'valueTerm':terms['Power Metric Value'],'unitTerm':terms['Unit Of Measure'],'unitOption':options['Unit Of Measure',unit]}})
    props=json.loads((root/'assets/active-power-snapshot.schema.json').read_text())['$defs']['sample']['properties']
    text={'type':'string','minLength':1,'maxLength':256};sha={'type':'string','pattern':'^[0-9a-f]{64}$'}
    common={'schemaVersion':const('1.0.0'),'sourceProjection':{'enum':['assets/function-bindings/generic.json','assets/function-bindings/ref01_connected.json']},'sourceProjectionSHA256':sha,'meterAssetId':text,'boundaryId':const('FACILITY_PCC'),'modelId':const(203),
        'sourceIdentity':deepcopy(props['sourceIdentity']),'observedAt':deepcopy(props['observedAt']),'receivedAt':deepcopy(props['receivedAt']),'evaluationAt':deepcopy(props['observedAt']),'maxAgeMs':{'type':'integer','minimum':1,'maximum':3600000},
        'simulationOnly':const(True),'controlAction':const('DENY'),'behavioralCasesRun':const(0)}
    input_schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:realityengine:energy:electrical-meter-reading:1.0.0',**obj({**common,'kind':const('SYNTHETIC_ELECTRICAL_METER_READING'),'quality':deepcopy(props['quality']),'blockHex':{'type':'string','pattern':'^([0-9a-fA-F]{4})+$','minLength':count*4,'maxLength':count*4}})}
    observations=[]
    for s in selections:
        observation=obj({'pointName':const(s['point']['definition']['name']),'aspect':const(s['aspect']),'metric':const(s['metric']),'unit':const(s['unit']),'bedesIdentifiers':obj({k:const(v) for k,v in s['ids'].items()}),
            'rawValue':{'type':['integer','null'],'minimum':-32767,'maximum':32767},'scaleExponent':{'type':['integer','null'],'minimum':-10,'maximum':10},'value':{'type':['string','null'],'pattern':r'^-?(0|[1-9]\d*)(\.\d+)?$'},'dataEligible':{'type':'boolean'},'reasons':{'type':'array','maxItems':8,'uniqueItems':True,'items':text}})
        observation['allOf']=[{'if':{'properties':{'dataEligible':const(True)},'required':['dataEligible']},'then':{'properties':{'value':{'type':'string'},'rawValue':{'type':'integer'},'scaleExponent':{'type':'integer'},'reasons':{'type':'array','maxItems':0}}},'else':{'properties':{'value':const(None),'reasons':{'type':'array','minItems':1}}}}]
        observations.append(observation)
    output={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:realityengine:energy:bedes-electrical-observations:1.0.0',**obj({**common,'kind':const('SYNTHETIC_BEDES_ELECTRICAL_OBSERVATIONS'),'bindingProfileSHA256':sha,'modelSourceSHA256':sha,'registerBlockSHA256':sha,'functionProjectionId':text,'sourceQuality':deepcopy(props['quality']),
        'opcuaDIFacet':obj({'sourceClassId':text,'sourceIsAbstract':const(True),'runtimeNodeInstantiation':const(False)}),
        'observations':{'type':'array','minItems':4,'maxItems':4,'prefixItems':observations,'items':False},'allDataEligible':{'type':'boolean'},'sourceAuthenticated':const(False),'nativeSourceWritten':const(False),'normativePropertyEquivalence':const(False)})}
    # Tuple entries carry eligibility conditions; enforce the batch flag without replacing their schemas.
    output['allOf']=[{'if':{'properties':{'allDataEligible':const(True)},'required':['allDataEligible']},'then':{'properties':{'observations':{'type':'array','items':{'type':'object','properties':{'dataEligible':const(True)}}},'sourceQuality':const('GOOD')}},'else':{'properties':{'observations':{'type':'array','contains':{'type':'object','required':['dataEligible'],'properties':{'dataEligible':const(False)}}}}}}]
    output['allOf'].append({'if':{'properties':{'sourceQuality':{'enum':['BAD','UNKNOWN']}},'required':['sourceQuality']},'then':{'properties':{'observations':{'type':'array','items':{'type':'object','properties':{'dataEligible':const(False)}}}}}})
    profile={'schemaVersion':'1.0.0','kind':'DRAFT_BEDES_ELECTRICAL_POINT_BINDING','modelId':203,'sourcePath':source,'sourceSHA256':digest(raw),'modelCommit':receipt['commit'],'registerCount':count,'byteOrder':'BIG_ENDIAN','missingInt16':32768,'missingScaleFactor':32768,'scaleRange':[-10,10],
        'bedesAuditSHA256':digest(audit),'inputSchemaSHA256':digest(encoded(input_schema)),'outputSchemaSHA256':digest(encoded(output)),'points':selections,'sourceAuthenticated':False,'normativePropertyEquivalence':False,'controlAction':'DENY','behavioralCasesRun':0}
    fixture=json.loads((root/'assets/meter-energy-interval.json').read_text());block=bytearray.fromhex(fixture['end']['blockHex'])
    for name,value in [('A',1250),('A_SF',-2),('PhV',2300),('PPV',4000),('V_SF',-1),('Hz',6000),('Hz_SF',-2)]:block[points[name]['offset']*2:points[name]['offset']*2+2]=(value&65535).to_bytes(2,'big')
    reading={k:deepcopy(fixture[k]) for k in ['schemaVersion','sourceProjection','sourceProjectionSHA256','meterAssetId','boundaryId','modelId','evaluationAt','maxAgeMs','controlAction','behavioralCasesRun']}
    reading.update({k:deepcopy(fixture['end'][k]) for k in ['sourceIdentity','observedAt','receivedAt','quality']});reading.update(kind='SYNTHETIC_ELECTRICAL_METER_READING',simulationOnly=True,blockHex=block.hex())
    return {'electrical-meter-reading.schema.json':input_schema,'bedes-electrical-observations.schema.json':output,'bedes-electrical-binding.json':profile,'electrical-meter-reading.json':reading}
def check(root):
    try:return [n+' drift' for n,d in render(root).items() if json.loads((root/'assets'/n).read_text())!=d]
    except (OSError,ValueError,KeyError,TypeError,StopIteration) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for n,d in render(ROOT).items():(ROOT/'assets'/n).write_bytes(encoded(d))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
