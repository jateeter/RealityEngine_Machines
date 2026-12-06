"""Independent analytical ramp oracle; never grants control or acceptance."""
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import subprocess
from ac01_dispatch import load_scenario
from durable_storage import ROOT

PROFILE='assets/ac01-ramp-profile.json'
FIELDS={'elapsedMs','storagePowerW','pccPowerW','storedEnergyKWh','importedKWh',
        'exportedKWh','chargedInputKWh','dischargedOutputKWh','conversionLossKWh'}


def load_profile(root=ROOT):
    raw=(root/PROFILE).read_bytes();p=json.loads(raw);scenario,sha=load_scenario(root)
    expected={'samplePeriodMs':250,'responseDelayMs':500,'slewRateWPerSecond':1000,
              'settlingToleranceW':50,'settlingDeadlineMs':4000,'observationWindowMs':5000,
              'intervalDurationMs':900000,'maxAbsoluteStoragePowerW':4000,
              'minPccPowerW':-2000,'maxPccPowerW':6000}
    if (p['kind']!='TEST_ONLY_GENERIC_AC01_SLEW_RESPONSE_PROFILE' or p['engineeringReview']!='PENDING'
            or p['controlAction']!='DENY' or p['completeCaseExecuted'] is not False
            or p['operationallyAuthorized'] is not False or p['hardwareMode']!='SIMULATED_REQUIRED_HARDWARE'
            or p['timeUnit']!='ms' or p['powerUnit']!='W' or p['energyUnit']!='kWh'
            or p['reserveKWh']!='3' or p['capacityKWh']!='10'
            or p['oraclePowerToleranceW']!='0.000001' or p['oracleEnergyToleranceKWh']!='0.000000001'
            or any(type(p[k]) is not int or p[k]!=v for k,v in expected.items())):
        raise ValueError('Exact unreviewed generic ramp scope required')
    if set(p['sourcePins'])!={'assets/ac01-dispatch-scenario.json','assets/generic-storage-screen-profile.json'}:
        raise ValueError('Ramp input pin set differs')
    for name,digest in p['sourcePins'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Ramp pinned source changed')
    return p,scenario,hashlib.sha256(raw).hexdigest()


def analytical_areas(start,target,base,seconds,p):
    """Integrate clipped continuous power analytically, splitting its sign roots.

    This uses no sampled recurrence and no values from the Node trace.
    Returns positive/negative storage and positive/negative PCC watt-seconds.
    """
    delay=F(p['responseDelayMs'],1000);rate=F(p['slewRateWPerSecond'])
    duration=abs(target-start)/rate;direction=1 if target>=start else -1
    def positive(x):return max(F(0),x)
    def primitive(t):
        return start*t+direction*rate*(positive(t-delay)**2-positive(t-delay-duration)**2)/2
    def power(t):return start+direction*rate*min(duration,positive(t-delay))
    cuts={F(0),seconds}
    for t in (delay,delay+duration):
        if 0<t<seconds:cuts.add(t)
    if target!=start:
        for level in (F(0),base):
            crossing=delay+(level-start)/(direction*rate)
            if delay<crossing<delay+duration and 0<crossing<seconds:cuts.add(crossing)
    out=charge=imports=exports=F(0)
    ordered=sorted(cuts)
    for a,b in zip(ordered,ordered[1:]):
        integral=primitive(b)-primitive(a);grid=base*(b-a)-integral
        if power((a+b)/2)>=0:out+=integral
        else:charge-=integral
        if base-power((a+b)/2)>=0:imports+=grid
        else:exports-=grid
    return out,charge,imports,exports,power(seconds)


def number(value):
    if type(value) not in (int,float) or not math.isfinite(value):
        raise ValueError('Finite numeric ramp observation required')
    return F(str(value))


def verify_trace(trace,root=ROOT):
    p,s,profile_sha=load_profile(root)
    if (trace.get('kind')!='TEST_ONLY_AC01_TIME_DOMAIN_RAMP_TRACE' or trace.get('simulationOnly') is not True
            or any(trace.get(k) is not False for k in ('operationallyAuthorized','completeCaseExecuted','domainAdmission'))
            or trace.get('controlAction')!='DENY' or len(trace.get('intervals',[]))!=5):
        raise ValueError('Explicit partial-only ramp trace required')
    times=[0,*range(250,5001,250),900000]
    energy=F(s['parameters']['openingStoredKWh']);start=F(s['parameters']['previousStorageKw'])*1000
    base=(F(s['parameters']['criticalDemandKw'])+F(s['parameters']['otherDemandKw'])-F(s['parameters']['pvGenerationKw']))*1000
    eta_c=F(s['parameters']['chargeEfficiency']);eta_d=F(s['parameters']['dischargeEfficiency'])
    accum={k:F(0) for k in ('importedKWh','exportedKWh','chargedInputKWh','dischargedOutputKWh','conversionLossKWh')}
    results=[];checks=0;power_eps=F(p['oraclePowerToleranceW']);energy_eps=F(p['oracleEnergyToleranceKWh'])
    for step,interval in enumerate(trace['intervals']):
        target=F(s['schedule'][step]['storagePowerKw'])*1000;samples=interval['samples']
        if (type(interval['step']) is not int or interval['step']!=step or number(interval['targetPowerW'])!=target
                or number(interval['openingPowerW'])!=start or abs(number(interval['openingStoredEnergyKWh'])-energy)>energy_eps
                or len(samples)!=len(times) or [r.get('elapsedMs') for r in samples]!=times
                or any(set(r)!=FIELDS or type(r['elapsedMs']) is not int for r in samples)):
            raise ValueError('Ramp ordinal, opening or time coverage differs')
        previous=None;last_expected=None;observed_max_slew=F(0)
        for sample,t in zip(samples,times):
            out,charge,imports,exports,power=analytical_areas(start,target,base,F(t,1000),p)
            expected={
                'storagePowerW':power,'pccPowerW':base-power,
                'storedEnergyKWh':energy+(charge*eta_c-out/eta_d)/3600000,
                'chargedInputKWh':accum['chargedInputKWh']+charge/3600000,
                'dischargedOutputKWh':accum['dischargedOutputKWh']+out/3600000,
                'importedKWh':accum['importedKWh']+imports/3600000,
                'exportedKWh':accum['exportedKWh']+exports/3600000,
                'conversionLossKWh':accum['conversionLossKWh']+(charge*(1-eta_c)+out*(1/eta_d-1))/3600000}
            for key,value in expected.items():
                if abs(number(sample[key])-value)>(power_eps if key.endswith('PowerW') else energy_eps):
                    raise ValueError('Independent ramp oracle mismatch: '+key)
                checks+=1
            if (abs(number(sample['storagePowerW']))>p['maxAbsoluteStoragePowerW']
                    or not p['minPccPowerW']<=number(sample['pccPowerW'])<=p['maxPccPowerW']
                    or not F(p['reserveKWh'])<=number(sample['storedEnergyKWh'])<=F(p['capacityKWh'])):
                raise ValueError('Ramp power, PCC or reserve bound exceeded')
            if previous is not None:
                slew=abs(number(sample['storagePowerW'])-number(previous['storagePowerW']))/F(t-previous['elapsedMs'],1000)
                observed_max_slew=max(observed_max_slew,slew)
                if slew>p['slewRateWPerSecond']:raise ValueError('Ramp slew bound exceeded')
            previous=sample;last_expected=expected
        settled=next((r['elapsedMs'] for i,r in enumerate(samples)
                      if all(abs(number(later['storagePowerW'])-target)<=p['settlingToleranceW'] for later in samples[i:])),None)
        if settled is None or settled>p['settlingDeadlineMs']:
            raise ValueError('Ramp response did not settle by deadline')
        # The analytical path is monotone between breakpoints. Its reserve extrema
        # occur at endpoints or storage-power zero; check that root explicitly.
        if start*target<0:
            root_time=F(p['responseDelayMs'],1000)+abs(start)/p['slewRateWPerSecond']
            out,charge,_,_,_=analytical_areas(start,target,base,root_time,p)
            at_root=energy+(charge*eta_c-out/eta_d)/3600000
            if not F(p['reserveKWh'])<=at_root<=F(p['capacityKWh']):raise ValueError('Inter-sample reserve excursion')
        results.append({'step':step,'settledAtMs':settled,'maxObservedSlewWPerSecond':float(observed_max_slew),'sampleCount':len(samples),'result':'UNREVIEWED_GENERIC_RESPONSE_OBSERVED_PASS'})
        energy=last_expected['storedEnergyKWh'];accum={k:last_expected[k] for k in accum};start=target
    totals={**accum,'closingStoredKWh':energy}
    if set(trace['totals'])!=set(totals):raise ValueError('Ramp total fields differ')
    for key,value in totals.items():
        if abs(number(trace['totals'][key])-value)>energy_eps:raise ValueError('Ramp total oracle mismatch')
        checks+=1
    return {'kind':'AC01_UNREVIEWED_RAMP_COMPONENT_NOT_ACCEPTANCE','partialExecutionStatus':'EXECUTED_PASS',
            'executionStatus':'BLOCKED_NOT_EXECUTED','caseId':'AC01','criterionId':'AC01_RAMP',
            'criterionQualified':False,'engineeringReview':'PENDING','completeCaseExecuted':False,
            'operationallyAuthorized':False,'controlAction':'DENY','domainAdmission':False,
            'profileSHA256':profile_sha,'independentNumericChecks':checks,'responseChecks':results,
            'analyticalTotals':{k:{'numerator':v.numerator,'denominator':v.denominator} for k,v in totals.items()},
            'remainingBlockers':['Engineering approval of generic response parameters and tolerances',
                                 'Integration of this time-domain state into the commanded plant and its protection/native observations',
                                 'Electrical-transient/breaker coupling and final operating Source/action/service qualification']}


def simulate(root=ROOT):
    _,s,_=load_profile(root)
    child=subprocess.run(['node',str(root/'tools/simulate_ac01_ramp.mjs')],input=json.dumps({'targetsW':[int(F(r['storagePowerKw'])*1000) for r in s['schedule']]}),capture_output=True,text=True,timeout=20)
    if child.returncode or len(child.stdout.encode())>1048576:
        raise ValueError('Bounded time-domain simulator refused')
    return json.loads(child.stdout)
