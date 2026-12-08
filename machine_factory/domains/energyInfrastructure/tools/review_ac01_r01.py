#!/usr/bin/env python3
"""Independent R01 arithmetic worksheet; no approval, native execution or writes."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def exact(value):return {'numerator':str(value.numerator),'denominator':str(value.denominator),'decimal':float(value)}


def assess(root=ROOT):
    root=Path(root)
    read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    scenario=read('assets/ac01-dispatch-scenario.json');ramp=read('assets/ac01-ramp-profile.json');limits=read('assets/generic-storage-screen-profile.json')
    params=scenario['parameters'];energy=F(params['openingStoredKWh']);minimum=energy;maximum=energy
    charge=F(0);discharge=F(0);previous=F(params['previousStorageKw']);interval=F(ramp['intervalDurationMs'],1000)
    delay=F(ramp['responseDelayMs'],1000);slew=F(ramp['slewRateWPerSecond'],1000)
    eta_c=F(params['chargeEfficiency']);eta_d=F(params['dischargeEfficiency']);net=F(params['criticalDemandKw'])+F(params['otherDemandKw'])-F(params['pvGenerationKw'])
    if interval!=F(params['intervalHours'])*3600 or interval>F(limits['maxIntervalHours'])*3600:raise ValueError('Inconsistent interval basis')
    if slew<=0 or not 0<=delay<interval:raise ValueError('Invalid declared response basis')
    rows=[];checks=[]
    def check(name,value):checks.append({'check':name,'passed':bool(value)})
    powers=[previous];pcc=[net-previous]
    for entry in scenario['schedule']:
        target=F(entry['storagePowerKw']);delta=target-previous;duration=abs(delta)/slew
        if delay+duration>interval:raise ValueError('Target cannot settle within interval')
        def power(t):
            if t<=delay:return previous
            if duration and t<delay+duration:return previous+delta*(t-delay)/duration
            return target
        knots={F(0),delay,delay+duration,interval}
        if previous*target<0:knots.add(delay+abs(previous)/slew)
        start=energy
        knots=sorted(knots)
        for a,b in zip(knots,knots[1:]):
            pa,pb=power(a),power(b);quantity=(pa+pb)*(b-a)/7200
            if quantity>=0:discharge+=quantity;energy-=quantity/eta_d
            else:charge-=quantity;energy-=quantity*eta_c
            minimum=min(minimum,energy);maximum=max(maximum,energy)
            powers.extend([pa,pb]);pcc.extend([net-pa,net-pb])
        check(entry['id']+':step-bound',abs(delta)<=F(limits['maxStepPowerChangeKw']))
        check(entry['id']+':target-pcc',net-target==F(entry['utilityPccTargetKw']))
        rows.append({'step':entry['id'],'targetKw':exact(target),'deltaKw':exact(delta),'openingKWh':exact(start),'closingKWh':exact(energy)})
        previous=target
    check('storage-power-bounds',min(powers)>=-F(limits['maxChargeKw']) and max(powers)<=F(limits['maxDischargeKw']))
    check('reserve-throughout-declared-ramps',minimum>=F(limits['reserveKWh']))
    check('capacity-throughout-declared-ramps',maximum<=F(limits['capacityKWh']))
    check('steady-balance-pcc-bounds',min(pcc)>=-F(limits['maxExportKw']) and max(pcc)<=F(limits['maxImportKw']))
    check('energy-conservation',energy==F(params['openingStoredKWh'])+charge*eta_c-discharge/eta_d)
    return {'kind':'AC01_R01_TECHNICAL_WORKSHEET_NOT_INDEPENDENT_APPROVAL','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'arithmetic':'Exact piecewise-linear integration split at storage zero crossings; energy extrema checked at every monotone segment endpoint. Does not reuse production ramp/oracle functions.',
      'scope':'Fixed nominal load/PV and efficiencies only; algebraic PCC envelope excludes RC transient/capacitor power and cannot qualify R02/R03.',
      'checks':checks,'allNominalArithmeticChecksPass':all(c['passed'] for c in checks),'steps':rows,
      'closingStoredKWh':exact(energy),'minimumStoredKWh':exact(minimum),'maximumStoredKWh':exact(maximum),
      'chargeInputKWh':exact(charge),'dischargeOutputKWh':exact(discharge),
      'reserveHeadroomKWh':exact(minimum-F(limits['reserveKWh'])),'capacityHeadroomKWh':exact(F(limits['capacityKWh'])-maximum),
      'importHeadroomKw':exact(F(limits['maxImportKw'])-max(pcc)),'exportHeadroomKw':exact(min(pcc)+F(limits['maxExportKw'])),
      'illustrativeSensitivityNotNativeExecution':{
        'plus100WNetDemandAtInitialCharging':{'pccKw':exact(net+F('0.1')+F(limits['maxChargeKw'])),'withinDeclaredImportLimit':net+F('0.1')+F(limits['maxChargeKw'])<=F(limits['maxImportKw'])},
        'dischargeEfficiency0_72WithSameSchedule':{'closingKWh':exact(F(params['openingStoredKWh'])+charge*eta_c-discharge/F('0.72')),'reserveMaintained':F(params['openingStoredKWh'])+charge*eta_c-discharge/F('0.72')>=F(limits['reserveKWh'])}},
      'formalDisposition':'PENDING_INDEPENDENT_REVIEW','reviewer':None,'controlAction':'DENY','completeCaseExecuted':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(assess(),indent=2))
