"""Reproduce the draft BEDES active-power contract; no native or operating authority."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
IDS = {'metricTerm': 'a822fb91-96bd-42b5-bc5d-e8f1548dab22',
       'metricOption': '9ee77602-520f-4069-9170-6b01cd495bb9',
       'valueTerm': '5d82db1b-f138-4a97-9387-e507a1d5f557',
       'unitTerm': '10645e3b-270a-4251-8153-36017540d539',
       'unitOption': 'cb6ed949-6415-454d-ae9a-4a2d5defb23b'}
def encoded(d): return (json.dumps(d, indent=2) + '\n').encode()
def obj(properties): return {'type':'object','additionalProperties':False,'required':list(properties),'properties':properties}
def const(x): return {'const':x}
def render(root):
    audit_bytes=(root/'assets/bedes-attribute-map.json').read_bytes()
    a=json.loads(audit_bytes); terms={t['name']:t for t in a['selectedTerms']}
    for name,key in [('Power Metric','metricTerm'),('Power Metric Value','valueTerm'),('Unit Of Measure','unitTerm')]:
        if terms[name]['uuid']!=IDS[key]:raise ValueError('BEDES term identity mismatch')
    for term,value,key in [('Power Metric','Power','metricOption'),('Unit Of Measure','W','unitOption')]:
        rows=[o for o in a['selectedListOptions'] if o['term']==term and o['value']==value]
        if len(rows)!=1 or rows[0]['uuid']!=IDS[key]:raise ValueError('BEDES option identity mismatch')
    if a['sources']['bedesVersion']!='2.5' or a['sources']['buildingSyncVersion']!='2.7.0':raise ValueError('BEDES audit cohort mismatch')
    source_schema_bytes=(root/'assets/active-power-snapshot.schema.json').read_bytes()
    source_schema=json.loads(source_schema_bytes)
    source_props=source_schema['$defs']['sample']['properties']
    text={'type':'string','minLength':1,'maxLength':256}; sha={'type':'string','pattern':'^[0-9a-f]{64}$'}
    quantity=obj({**{k:const(v) for k,v in IDS.items()},'metric':const('Power'),'unit':const('W'),
                  'value':{'type':['string','null'],'pattern':r'^-?(0|[1-9]\d*)(\.\d+)?$'},'positiveDirection':const('IMPORT')})
    facet=obj({'sourceClassId':deepcopy(text),'sourceIsAbstract':const(True),'runtimeNodeInstantiation':const(False)})
    evidence={'anyOf':[obj({'kind':const('PROJECT_SNAPSHOT'),'modelId':const(None),'modelSourceSHA256':const(None),'registerBlockSHA256':const(None)}),obj({'kind':const('OFFLINE_SUNSPEC_REGISTER_SUBSET'),'modelId':{'enum':[103,203]},'modelSourceSHA256':deepcopy(sha),'registerBlockSHA256':deepcopy(sha)})]}
    observation=obj({'sampleId':deepcopy(text),'assetId':deepcopy(text),'functionProjectionId':deepcopy(text),
        'functionConcept':{'enum':['Meter','Load','Generator']},'boundaryId':deepcopy(text),
        'sourceIdentity':deepcopy(source_props['sourceIdentity']),
        'observedAt':deepcopy(source_props['observedAt']),'receivedAt':deepcopy(source_props['receivedAt']),
        'sourceQuality':deepcopy(source_props['quality']), 'dataEligible':{'type':'boolean'},
        'reasons':{'type':'array','maxItems':16,'items':deepcopy(text)},'quantity':quantity,'opcuaDIFacet':facet,'sourceEvidence':evidence})
    observation['allOf']=[{'if':{'type':'object','properties':{'dataEligible':const(True)},'required':['dataEligible']},
        'then':{'properties':{'sourceQuality':const('GOOD'),'quantity':{'type':'object','properties':{'value':{'type':'string'}}},'reasons':{'type':'array','maxItems':0}}},
        'else':{'properties':{'quantity':{'type':'object','properties':{'value':const(None)}},'reasons':{'type':'array','minItems':1}}}}]
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema',
        '$id':'urn:realityengine:energy:bedes-active-power-observations:1.0.0',
        **obj({'schemaVersion':const('1.0.0'),'kind':const('SYNTHETIC_BEDES_ACTIVE_POWER_OBSERVATIONS'),
        'sourceProjection':deepcopy(source_schema['properties']['sourceProjection']), 'sourceProjectionSHA256':deepcopy(sha),
        'bedesAuditSHA256':deepcopy(sha),'bindingProfileSHA256':deepcopy(sha),
        'evaluationAt':deepcopy(source_schema['properties']['evaluationAt']),
        'errors':const([]),
        'observations':{'type':'array','minItems':1,'maxItems':32,'items':observation},
        'allDataEligible':{'type':'boolean'},'sourceAuthenticated':const(False),'nativeSourceWritten':const(False),
        'normativePropertyEquivalence':const(False),'resourceViewsAddedToFacilityNet':const(False),
        'simulationOnly':const(True),'controlAction':const('DENY'),'behavioralCasesRun':const(0)})}
    schema['allOf']=[{'if':{'type':'object','properties':{'allDataEligible':const(True)},'required':['allDataEligible']},
        'then':{'properties':{'observations':{'type':'array','items':{'type':'object','properties':{'dataEligible':const(True)}}}}},
        'else':{'properties':{'observations':{'type':'array','contains':{'type':'object','required':['dataEligible'],'properties':{'dataEligible':const(False)}}}}}}]
    profile={'schemaVersion':'1.0.0','kind':'DRAFT_BEDES_ACTIVE_POWER_BINDING',
        'sourceAudit':'assets/bedes-attribute-map.json','sourceAuditSHA256':hashlib.sha256(audit_bytes).hexdigest(),
        'outputSchema':'assets/bedes-power-observations.schema.json','outputSchemaSHA256':hashlib.sha256(encoded(schema)).hexdigest(),
        'sourceSnapshotSchema':'assets/active-power-snapshot.schema.json','sourceSnapshotSchemaSHA256':hashlib.sha256(source_schema_bytes).hexdigest(),
        'bedesVersion':'2.5','buildingSyncVersion':'2.7.0','sourcePropertyId':'project:activePower',
        'ids':IDS,'metric':'Power','unit':'W','positiveDirection':'IMPORT',
        'voltageCurrentFrequencySupported':False,'controlAction':'DENY','behavioralCasesRun':0}
    return {'bedes-power-observations.schema.json':schema,'bedes-power-binding.json':profile}
def check(root):
    try:
        return [name+' drift' for name,d in render(root).items() if json.loads((root/'assets'/name).read_text())!=d]
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for name,d in render(ROOT).items():(ROOT/'assets'/name).write_bytes(encoded(d))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
