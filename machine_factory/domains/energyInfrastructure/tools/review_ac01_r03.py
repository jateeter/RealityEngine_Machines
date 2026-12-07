#!/usr/bin/env python3
"""R03 numerical convergence study, not engineering approval or native execution."""
import hashlib
import json
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def equilibrium(demand, voltage=240., resistance=.08):
    discriminant = voltage*voltage-4*resistance*demand
    if discriminant <= 0:
        raise ValueError('No strictly stable high-voltage root')
    return (voltage+math.sqrt(discriminant))/2


def solve(profile, scenario, step_ms):
    if step_ms not in (1,2,4): raise ValueError('Declared convergence steps are 1, 2 and 4 ms')
    c = profile['equivalentBusCapacitanceF']; r = profile['lineResistancePerPhaseOhm']/3
    vg = profile['gridPhaseVoltageV']; net = profile['criticalDemandW']+profile['otherDemandW']-profile['pvPowerW']
    previous = float(scenario['parameters']['previousStorageKw'])*1000
    initial = c*equilibrium(net-previous,vg,r)**2/2
    energy = initial; imported = exported = loss = work = 0.; rows = []; h = step_ms/1000
    for row in scenario['schedule']:
        target = float(row['storagePowerKw'])*1000
        def power(t): return previous+math.copysign(min(abs(target-previous),1000*max(0,t-.5)),target-previous)
        def derivative(e,t):
            v = math.sqrt(2*e/c); grid = v*(vg-v)/r
            return (grid+power(t)-net,max(grid,0),max(-grid,0),(vg-v)**2/r,power(t)-net)
        samples=[]
        for ms in range(step_ms,5001,step_ms):
            t=(ms-step_ms)/1000
            a=derivative(energy,t); b=derivative(energy+h*a[0]/2,t+h/2)
            d=derivative(energy+h*b[0]/2,t+h/2); e=derivative(energy+h*d[0],t+h)
            increments=[h*(a[i]+2*b[i]+2*d[i]+e[i])/6 for i in range(5)]
            energy+=increments[0]; imported+=increments[1]; exported+=increments[2]; loss+=increments[3]; work+=increments[4]
            if ms%500==0: samples.append(math.sqrt(2*energy/c))
        voltage=equilibrium(net-target,vg,r)
        gap=abs(math.sqrt(2*energy/c)-voltage)
        energy=c*voltage**2/2
        imported+=max(net-target,0)*895; exported+=max(target-net,0)*895
        work+=(target-net)*895; loss+=(vg-voltage)**2/r*895
        rows.append({'step':row['id'],'equilibriumVoltageV':voltage,'feederLossW':(vg-voltage)**2/r,'localTimeConstantSeconds':c*voltage*r/(2*voltage-vg),'preCompressionVoltageGapV':gap,'commonSamplesVoltageV':samples,'cumulativeEnergyResidualJ':energy-initial-imported+exported-work})
        previous=target
    return {'stepMs':step_ms,'rows':rows,'importJ':imported,'exportJ':exported,'lineLossJ':loss}


def assess(root=ROOT):
    root=Path(root); read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']: raise ValueError('Review source changed: '+pin['path'])
    p=read('assets/ac01-electrical-profile.json'); s=read('assets/ac01-dispatch-scenario.json')
    runs=[solve(p,s,h) for h in (4,2,1)]
    def difference(a,b):
        return {'stepsMs':[a['stepMs'],b['stepMs']],'maxCommonSampleVoltageDifferenceV':max(abs(x-y) for ar,br in zip(a['rows'],b['rows']) for x,y in zip(ar['commonSamplesVoltageV'],br['commonSamplesVoltageV'])),'maxCumulativeEnergyDifferenceJ':max(abs(a[k]-b[k]) for k in ('importJ','exportJ','lineLossJ'))}
    differences=[difference(runs[0],runs[1]),difference(runs[1],runs[2])]
    checks={'stepRefinementWithinDeclaredVoltageTolerance':all(x['maxCommonSampleVoltageDifferenceV']<=p['oracleVoltageToleranceV'] for x in differences),'stepRefinementWithinDeclaredEnergyTolerance':all(x['maxCumulativeEnergyDifferenceJ']<=p['oracleEnergyToleranceJ'] for x in differences),'equilibriumCompressionWithinTolerance':all(row['preCompressionVoltageGapV']<=p['settledVoltageToleranceV'] for run in runs for row in run['rows']),'energyConservationWithinTolerance':all(abs(row['cumulativeEnergyResidualJ'])<=p['oracleEnergyToleranceJ'] for run in runs for row in run['rows'])}
    return {'kind':'AC01_R03_NUMERICAL_STUDY_NOT_APPROVAL','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'checks':checks,'allChecksPass':all(checks.values()),'runs':runs,'refinementDifferences':differences,'limitations':['Same reduced balanced RMS RC equations; convergence does not validate physical fidelity or establish a rigorous error bound.','Connected nominal trajectory only; fault and islanded service require R05.','Generic capacitance is an equivalent envelope parameter; no equipment or inverter model is identified.','No new native integrated case or physical test executed.'],'formalDisposition':'PENDING_INDEPENDENT_REVIEW','completeCaseExecuted':False,'signedCertificateIssued':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__': print(json.dumps(assess(),indent=2))
