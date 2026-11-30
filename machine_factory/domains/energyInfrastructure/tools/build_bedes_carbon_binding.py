"""Reproduce the draft BEDES emissions-factor composite and schema."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from build_bedes_power_binding import obj, const, encoded
ROOT=Path(__file__).resolve().parents[1]
IDS={'factorTerm':'23408f8b-3d5c-45f6-9cbd-e58a12fc05a5','gasTerm':'bc5f9900-f196-4abe-bed5-4f9da54fd7f5','gasOption':'06e2a7ff-3b4e-4b15-bd10-34ae01fd347d','denominatorUnitTerm':'10645e3b-270a-4251-8153-36017540d539','denominatorUnitOption':'382b3184-95b7-4e5e-a657-41a32c18ca75'}
BASIS={'gasBasis':'CO2e','gwpBasis':'SYNTHETIC_GWP_BASIS','emissionsScope':'DIRECT','energyBoundary':'IMPORTED_ELECTRICITY_AT_PCC','signalType':'ATTRIBUTIONAL_AVERAGE','reportingBasis':'LOCATION_BASED','geography':'SYNTHETIC_ZONE','factorUnit':'gCO2e/kWh','dataRole':'SYNTHETIC_OBSERVATION'}
def digest(b):return hashlib.sha256(b).hexdigest()
def render(root):
    a=json.loads((root/'assets/bedes-attribute-map.json').read_text())
    for name,key in [('Emissions Factor','factorTerm'),('Emission Gas Type','gasTerm'),('Unit Of Measure','denominatorUnitTerm')]:
        rows=[t for t in a['selectedTerms'] if t['name']==name and t['uuid']==IDS[key]]
        if len(rows)!=1:raise ValueError('BEDES carbon term mismatch')
        if name=='Emissions Factor' and rows[0]['sourceUnit']!='kg/unit':raise ValueError('BEDES factor source unit mismatch')
    for term,value,key in [('Emission Gas Type','CO2e','gasOption'),('Unit Of Measure','kWh','denominatorUnitOption')]:
        if sum(o['term']==term and o['value']==value and o['uuid']==IDS[key] for o in a['selectedListOptions'])!=1:raise ValueError('BEDES carbon option mismatch')
    if a['sources']['bedesVersion']!='2.5' or a['sources']['buildingSyncVersion']!='2.7.0':raise ValueError('BEDES cohort mismatch')
    text={'type':'string','minLength':1,'maxLength':256};sha={'type':'string','pattern':'^[0-9a-f]{64}$'}
    decimal={'type':['string','null'],'maxLength':68,'pattern':r'^(0|[1-9]\d*)(\.\d+)?$'}
    ratio={'anyOf':[const(None),obj({'numerator':{'type':'string','pattern':r'^(0|[1-9]\d*)$'},'denominator':{'type':'string','pattern':r'^[1-9]\d*$'}})]}
    energy=deepcopy(json.loads((root/'assets/bedes-energy-interval.schema.json').read_text()));energy.pop('$id');energy.pop('$schema')
    stamp={'type':'string','format':'date-time'}
    factor=obj({'bedesIdentifiers':obj({k:const(v) for k,v in IDS.items()}),'gas':const('CO2e'),'unit':const('kgCO2e/kWh'),
        'value':decimal,'sourceValueGCO2ePerKWh':decimal,'providerId':const('SYNTHETIC_PROVIDER'),'revision':text,'rights':const('SYNTHETIC_FIXTURE_ONLY'),
        'issuedAt':stamp,'validUntil':stamp,'intervalStart':stamp,'intervalEnd':stamp,'sourceQuality':{'enum':['GOOD','BAD','UNKNOWN']},'sourceFactorSHA256':sha,
        'providerQualified':const(False),'sourceAuthenticated':const(False)})
    row=obj({'id':text,'energy':energy,'factor':factor,'dataEligible':{'type':'boolean'},'reasons':{'type':'array','maxItems':32,'items':text}})
    row['allOf']=[{'if':{'properties':{'dataEligible':const(True)},'required':['dataEligible']},'then':{'properties':{'energy':{'type':'object','properties':{'dataEligible':const(True)}},'factor':{'type':'object','properties':{'value':{'type':'string'},'sourceValueGCO2ePerKWh':{'type':'string'},'sourceQuality':const('GOOD')}},'reasons':{'type':'array','maxItems':0}}},'else':{'properties':{'factor':{'type':'object','properties':{'value':const(None)}},'reasons':{'type':'array','minItems':1}}}}]
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:realityengine:energy:bedes-carbon-ledger:1.0.0',**obj({
        'schemaVersion':const('1.0.0'),'kind':const('SYNTHETIC_BEDES_IMPORT_CARBON_LEDGER'),'bindingProfileSHA256':sha,'inputSHA256':sha,'evaluationAt':stamp,'basis':obj({k:const(v) for k,v in BASIS.items()}),
        'rows':{'type':'array','minItems':1,'maxItems':100,'items':row},'dataEligible':{'type':'boolean'},
        'importedKWh':ratio,'exportedKWhSeparate':ratio,'allocatedEmissionsGCO2e':ratio,'intensityGCO2ePerKWh':ratio,
        'intensityStatus':{'enum':['UNKNOWN_INPUT','UNDEFINED_ZERO_IMPORTED_ENERGY','EXACT_SYNTHETIC_RATIO']},
        'accountingUse':const('RETROSPECTIVE_ONLY'),'metricSemantics':const('PROJECT_IMPORTED_ELECTRICITY_RATIO_NOT_BEDES_PREMISES_INTENSITY'),
        'exportCreditApplied':const(False),'providerQualified':const(False),'nativeSourceWritten':const(False),'normativePropertyEquivalence':const(False),'simulationOnly':const(True),'controlAction':const('DENY'),'behavioralCasesRun':const(0)})}
    schema['allOf']=[{'if':{'properties':{'dataEligible':const(True)},'required':['dataEligible']},'then':{'properties':{'rows':{'type':'array','items':{'type':'object','properties':{'dataEligible':const(True)}}},'intensityStatus':{'enum':['UNDEFINED_ZERO_IMPORTED_ENERGY','EXACT_SYNTHETIC_RATIO']},**{k:{'type':'object'} for k in ['importedKWh','exportedKWhSeparate','allocatedEmissionsGCO2e']}}},'else':{'properties':{'rows':{'type':'array','contains':{'type':'object','required':['dataEligible'],'properties':{'dataEligible':const(False)}}},'intensityStatus':const('UNKNOWN_INPUT'),**{k:const(None) for k in ['importedKWh','exportedKWhSeparate','allocatedEmissionsGCO2e','intensityGCO2ePerKWh']}}}},
        {'if':{'properties':{'intensityStatus':const('EXACT_SYNTHETIC_RATIO')},'required':['intensityStatus']},'then':{'properties':{'intensityGCO2ePerKWh':{'type':'object'}}},'else':{'properties':{'intensityGCO2ePerKWh':const(None)}}}]
    pins=['assets/bedes-attribute-map.json','assets/bedes-energy-binding.json','assets/bedes-energy-interval.schema.json','assets/bedes-carbon-ledger.schema.json']
    profile={'schemaVersion':'1.0.0','kind':'DRAFT_BEDES_CARBON_FACTOR_BINDING','bedesVersion':'2.5','buildingSyncVersion':'2.7.0','ids':IDS,'basis':BASIS,'sourceUnit':'gCO2e/kWh','targetUnit':'kgCO2e/kWh','conversionDivisor':1000,
        'pins':{p:digest(encoded(schema) if p.endswith('bedes-carbon-ledger.schema.json') else (root/p).read_bytes()) for p in pins},'providerQualified':False,'controlAction':'DENY','behavioralCasesRun':0}
    return {'bedes-carbon-ledger.schema.json':schema,'bedes-carbon-binding.json':profile}
def check(root):
    try:return [n+' drift' for n,d in render(root).items() if json.loads((root/'assets'/n).read_text())!=d]
    except (OSError,ValueError,KeyError,TypeError) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for n,d in render(ROOT).items():(ROOT/'assets'/n).write_bytes(encoded(d))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
