"""Exact expectations and independent wire/protection checks for durable AC01 ramps."""
from fractions import Fraction as F
import hashlib
import json
from durable_storage import ROOT
from ac01_ramp import load_profile,analytical_areas,verify_trace


def opening_selector():
    name='assets/storage-device-opening-profile.json'
    return {'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':name,
            'profileSHA256':hashlib.sha256((ROOT/name).read_bytes()).hexdigest()}


def initialization():
    return {'kind':'TEST_ONLY_DURABLE_AC01_RAMP_INITIALIZATION','opening':opening_selector(),
            'responseProfileSHA256':load_profile()[2]}


def q(value):return F(int(value['numerator']),int(value['denominator']))
def floor_to(value,scale):return F(value.numerator*scale//value.denominator,scale)


def expectations():
    p,s,_=load_profile();energy=F(s['parameters']['openingStoredKWh']);start=F(-4000)
    imports=exports=charged=discharged=loss=F(0);rows=[]
    for row in s['schedule']:
        target=F(row['storagePowerKw'])*1000
        out,charge,imp,exp,_=analytical_areas(start,target,F(2000),F(900),p)
        energy+=(charge*F(9,10)-out/F(4,5))/3600000
        imports+=imp/3600000;exports+=exp/3600000;charged+=charge/3600000;discharged+=out/3600000
        loss+=(charge/F(10)+out/F(4))/3600000
        rows.append({'storedKWh':energy,'pccKw':F(2)-target/1000,'importedKWh':imports,
                     'exportedKWh':exports,'chargedInputKWh':charged,'dischargedOutputKWh':discharged,
                     'conversionLossKWh':loss})
        start=target
    return rows


def verify_observation(observation,step):
    expected=expectations()[step]
    if (observation.get('responseModel')!='TEST_ONLY_CONTINUOUS_SLEW'
            or q(observation['exactDynamicState']['storedEnergyKWh'])!=expected['storedKWh']
            or F(observation['storedEnergyKWh'])!=floor_to(expected['storedKWh'],1000000)):
        raise ValueError('Dynamic exact/display energy differs from analytical state')
    return expected


def verify_journal(journal):
    if journal['schemaVersion']!='1.2.0' or journal['initialization']!=initialization() or len(journal['events'])!=5:
        raise ValueError('Complete source-bound dynamic journal required')
    p,s,sha=load_profile();rows=expectations();intervals=[];wire_checks=0
    meter_profile=json.loads((ROOT/'assets/sunspec-power-profile.json').read_text())
    power_profile=next(x for x in meter_profile['models'] if x['modelId']==203)
    counters=json.loads((ROOT/'assets/meter-energy-profile.json').read_text())
    opening=json.loads((ROOT/'assets/storage-device-opening-profile.json').read_text())
    initial_raw=bytes.fromhex(opening['meterEndpoint']['blockHex'])
    def counter(raw,name):
        at=counters['points'][name]['offset']*2
        return F(int.from_bytes(raw[at:at+4],'big'),100000)
    baseline_import=counter(initial_raw,'TotWhImp');baseline_export=counter(initial_raw,'TotWhExp')
    energy=F('3.6');start=F(-4000);imports=exports=F(0)
    for step,event in enumerate(journal['events']):
        receipt=event['receipt'];trace=receipt['rampTrace'];samples=receipt['dynamicSamples'];target=F(s['schedule'][step]['storagePowerKw'])*1000
        if (event['operation']!='STEP' or not receipt['applied'] or receipt['replayed']
                or event['payload']['id']!=s['schedule'][step]['id']
                or event['payload']['storagePowerKw']!=s['schedule'][step]['storagePowerKw']
                or len(samples)!=22 or [v['elapsedMs'] for v in samples]!=[0,*range(250,5001,250),900000]):
            raise ValueError('Dynamic journal target or trajectory coverage differs')
        for sample in samples:
            out,charge,imp,exp,power=analytical_areas(start,target,F(2000),F(sample['elapsedMs'],1000),p)
            exact=energy+(charge*F(9,10)-out/F(4,5))/3600000
            ei=baseline_import+imports+imp/3600000;ee=baseline_export+exports+exp/3600000
            raw=bytes.fromhex(sample['blockHex']);offset=power_profile['powerOffset']*2
            actual_power=F(int.from_bytes(raw[offset:offset+2],'big',signed=True))
            if (q(sample['exactStoredEnergyKWh'])!=exact or q(sample['exactImportedKWh'])!=ei
                    or q(sample['exactExportedKWh'])!=ee or sample['storagePowerW']!=power
                    or sample['pccPowerW']!=2000-power or actual_power!=2000-power
                    or counter(raw,'TotWhImp')!=floor_to(ei,100000)
                    or counter(raw,'TotWhExp')!=floor_to(ee,100000)
                    or F(sample['protectionStoredEnergyKWh'])!=floor_to(exact,1000000)):
                raise ValueError('Dynamic exact state, protection projection or raw meter differs')
            wire_checks+=9
        verify_observation(receipt['observation'],step)
        if receipt['meterInterval']['input']['end']['blockHex']!=receipt['observation']['blockHex']:
            raise ValueError('Dynamic interval endpoint differs from committed meter')
        intervals.append(trace);energy=rows[step]['storedKWh'];imports=rows[step]['importedKWh'];exports=rows[step]['exportedKWh'];start=target
    last=journal['events'][-1]['receipt']['observation']['exactDynamicState']
    totals={name:float(q(last[name])) for name in ('chargedInputKWh','dischargedOutputKWh','conversionLossKWh')}
    totals.update(importedKWh=float(q(last['importedKWh'])-baseline_import),
                  exportedKWh=float(q(last['exportedKWh'])-baseline_export),closingStoredKWh=float(q(last['storedEnergyKWh'])))
    oracle=verify_trace({'kind':'TEST_ONLY_AC01_TIME_DOMAIN_RAMP_TRACE','simulationOnly':True,
        'operationallyAuthorized':False,'completeCaseExecuted':False,'domainAdmission':False,'controlAction':'DENY',
        'intervals':intervals,'totals':totals})
    return {'result':'DURABLE_DYNAMIC_ORACLES_PASS','independentTrajectoryWireChecks':wire_checks,
            'independentRampNumericChecks':oracle['independentNumericChecks'],'responseChecks':oracle['responseChecks'],
            'analyticalTotals':oracle['analyticalTotals'],'engineeringReview':'PENDING','criterionQualified':False,
            'completeCaseExecuted':False,'domainAdmission':False,'profileSHA256':sha}
