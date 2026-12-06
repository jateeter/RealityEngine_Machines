"""Independent energy-state electrical solver and coupled readback checks."""
from fractions import Fraction as F
import hashlib,json,math
from durable_storage import ROOT
from ac01_dynamic import initialization as ramp_initialization,expectations as ramp_expectations,q,floor_to
from ac01_dispatch import load_scenario


def profile():
    raw=(ROOT/'assets/ac01-electrical-profile.json').read_bytes();p=json.loads(raw)
    expected={'gridPhaseVoltageV':240,'gridFrequencyHz':60,'lineResistancePerPhaseOhm':0.24,
      'equivalentBusCapacitanceF':0.25,'pllTimeConstantSeconds':0.05,'integrationStepMs':1,
      'transientWindowMs':5000,'settledVoltageToleranceV':0.000001,'oracleVoltageToleranceV':0.00002,
      'oracleEnergyToleranceJ':0.05,'openLatencyMs':100,'closeLatencyMs':100,
      'seriesProtectionOpenLatencyMs':5,'underVoltageLoadCutoffV':200,'criticalDemandW':2000,
      'otherDemandW':1000,'pvPowerW':1000,'postTripObservationMs':1000}
    expected.update(bleederResistanceOhm=1000,numericalCounterRoundoffRaw=0.000001)
    if (p['kind']!='TEST_ONLY_BALANCED_RMS_RC_PCC_NETWORK' or p['engineeringReview']!='PENDING'
            or p['controlAction']!='DENY' or p['operationallyAuthorized'] is not False
            or any(type(p[k]) not in (int,float) or p[k]!=v for k,v in expected.items())):
        raise ValueError('Explicit fixed unreviewed electrical assumptions required')
    for name,sha in p['sourcePins'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Electrical input pin changed')
    return p,hashlib.sha256(raw).hexdigest()


def initialization():
    return {**ramp_initialization(),'kind':'TEST_ONLY_DURABLE_AC01_COUPLED_INITIALIZATION',
            'electricalProfileSHA256':profile()[1]}


def quantize_raw(value):return math.floor(round(value,6))


def expectations():
    """RK4 of capacitor ENERGY at 2 ms, vs JS voltage state / 1 ms trapezoids."""
    p,_=profile();s,_=load_scenario();c=p['equivalentBusCapacitanceF'];r=p['lineResistancePerPhaseOhm']/3;vg=p['gridPhaseVoltageV']
    def eq(demand):return (vg+math.sqrt(vg*vg-4*r*demand))/2
    def watts(e):
        v=math.sqrt(2*e/c);return v*(vg-v)/r
    energy=c*eq(6000)**2/2;imp=exp=loss=0.;start=-4000;rows=[];h=.002
    for step,row in enumerate(s['schedule']):
        target=float(F(row['storagePowerKw'])*1000);samples=[]
        def power(t):return start+math.copysign(min(abs(target-start),1000*max(0.,t-.5)),target-start) if target!=start else start
        def derivative(e,t):
            v=math.sqrt(2*e/c);pg=watts(e)
            return (pg+power(t)-2000,max(pg,0),max(-pg,0),(vg-v)**2/r)
        def observed(ms):
            v=math.sqrt(2*energy/c)
            return {'elapsedMs':ms,'phaseVoltageV':v,'pccPowerW':watts(energy),'importedKWh':imp/3600000,'exportedKWh':exp/3600000,
                    'lineLossJ':loss,'capacitorEnergyJ':energy,'storagePowerW':power(ms/1000)}
        samples.append(observed(0))
        for ms in range(2,5001,2):
            t=(ms-2)/1000;k1=derivative(energy,t);k2=derivative(energy+h*k1[0]/2,t+h/2)
            k3=derivative(energy+h*k2[0]/2,t+h/2);k4=derivative(energy+h*k3[0],t+h)
            increments=[h*(k1[i]+2*k2[i]+2*k3[i]+k4[i])/6 for i in range(4)]
            energy+=increments[0];imp+=increments[1];exp+=increments[2];loss+=increments[3]
            if ms%250==0:samples.append(observed(ms))
        demand=2000-target;v=eq(demand)
        if abs(math.sqrt(2*energy/c)-v)>p['settledVoltageToleranceV']:raise ValueError('Independent electrical solve failed settling')
        energy=c*v*v/2;imp+=max(demand,0)*895;exp+=max(-demand,0)*895;loss+=(vg-v)**2/r*895
        samples.append(observed(900000));rows.append({'step':step,'samples':samples,'storedKWh':ramp_expectations()[step]['storedKWh'],
            'pccKw':F(2000)-F(str(target)),'importedKWh':F(str(imp/3600000)),'exportedKWh':F(str(exp/3600000))})
        rows[-1]['pccKw']/=1000;start=target
    return rows


def verify_observation(observation,step):
    r=expectations()[step];e=r['samples'][-1];p,_=profile()
    if (observation['responseModel']!='TEST_ONLY_RC_ELECTRICAL_COUPLED_SLEW'
            or q(observation['exactDynamicState']['storedEnergyKWh'])!=r['storedKWh']
            or F(observation['storedEnergyKWh'])!=floor_to(r['storedKWh'],1000000)
            or abs(observation['electricalState']['phaseVoltageV']-e['phaseVoltageV'])>p['oracleVoltageToleranceV']):
        raise ValueError('Coupled committed state differs from independent solve')
    return r


def verify_journal(journal):
    if journal['schemaVersion']!='1.3.0' or journal['initialization']!=initialization() or len(journal['events'])!=5:
        raise ValueError('Five-command coupled journal required before fault injection')
    expected=expectations();p,sha=profile();checks=0
    opening=json.loads((ROOT/'assets/storage-device-opening-profile.json').read_text());raw=bytes.fromhex(opening['meterEndpoint']['blockHex'])
    energy_profile=json.loads((ROOT/'assets/meter-energy-profile.json').read_text())
    def counter(block,name):
        at=energy_profile['points'][name]['offset']*2;return int.from_bytes(block[at:at+4],'big')
    bases={name:counter(raw,name) for name in ('TotWhImp','TotWhExp')}
    binding=json.loads((ROOT/'assets/bedes-electrical-binding.json').read_text())
    power_profile=next(v for v in json.loads((ROOT/'assets/sunspec-power-profile.json').read_text())['models'] if v['modelId']==203)
    initial_voltage=(p['gridPhaseVoltageV']+math.sqrt(p['gridPhaseVoltageV']**2-4*(p['lineResistancePerPhaseOhm']/3)*6000))/2
    initial_cap=p['equivalentBusCapacitanceF']*initial_voltage**2/2
    references=ramp_expectations()
    for step,event in enumerate(journal['events']):
        receipt=event['receipt'];actual=receipt['electricalTrace']['samples'];want=expected[step]['samples']
        if len(actual)!=22 or len(receipt['dynamicSamples'])!=22:raise ValueError('Electrical trace coverage incomplete')
        for a,b,d in zip(actual,want,receipt['dynamicSamples']):
            if a['elapsedMs']!=b['elapsedMs'] or d['elapsedMs']!=b['elapsedMs']:raise ValueError('Electrical trace clock differs')
            if abs(a['phaseVoltageV']-b['phaseVoltageV'])>p['oracleVoltageToleranceV']:raise ValueError('Electrical voltage solver mismatch')
            for name in ('importedKWh','exportedKWh'):
                if abs(a[name]-b[name])*3600000>p['oracleEnergyToleranceJ']:raise ValueError('Electrical energy solver mismatch')
            block=bytes.fromhex(d['blockHex'])
            for name,field in [('TotWhImp','importedKWh'),('TotWhExp','exportedKWh')]:
                if counter(block,name)!=quantize_raw(bases[name]+b[field]*100000):raise ValueError('Coupled raw energy counter differs')
            if abs(a['pccPowerW']-3*a['phaseVoltageV']*(p['gridPhaseVoltageV']-a['phaseVoltageV'])/p['lineResistancePerPhaseOhm'])>.00001:
                raise ValueError('PCC voltage/current power coupling differs')
            if a['effectiveIsolation']!='CLOSED' or a['pccPosition']!='CLOSED':raise ValueError('Connected dispatch lost PCC connection')
            if (len(block)!=power_profile['registerCount']*2 or int.from_bytes(block[:2],'big')!=203
                    or int.from_bytes(block[2:4],'big')!=power_profile['registerCount']-2):raise ValueError('Coupled meter frame differs')
            def word(at):return int.from_bytes(block[at*2:at*2+2],'big',signed=True)
            if word(power_profile['scaleOffset'])!=0 or abs(word(power_profile['powerOffset'])-b['pccPowerW'])>.501:
                raise ValueError('Coupled raw PCC power differs')
            quantities={'A':(abs(p['gridPhaseVoltageV']-b['phaseVoltageV'])/p['lineResistancePerPhaseOhm'],-2,.0051),
                        'PhV':(b['phaseVoltageV'],-1,.0501),'PPV':(math.sqrt(3)*b['phaseVoltageV'],-1,.0501),
                        'Hz':(p['gridFrequencyHz'],-2,.0051)}
            for entry in binding['points']:
                value,sf,tolerance=quantities[entry['point']['definition']['name']]
                if word(entry['scale']['offset'])!=sf or abs(word(entry['point']['offset'])*10**sf-value)>tolerance:
                    raise ValueError('Coupled electrical point readback differs')
            if abs(a['lineLossJ']-b['lineLossJ'])>p['oracleEnergyToleranceJ']:raise ValueError('Independent feeder loss differs')
            checks+=13
        verify_observation(receipt['observation'],step)
        last=actual[-1];reference=references[step]
        balance=(last['importedKWh']-last['exportedKWh']-float(reference['importedKWh']-reference['exportedKWh']))*3600000
        if abs(balance-(last['capacitorEnergyJ']-initial_cap))>p['oracleEnergyToleranceJ']:raise ValueError('Electrical capacitor energy balance differs')
        checks+=1
    return {'result':'COUPLED_ELECTRICAL_ORACLES_PASS','independentElectricalChecks':checks,
            'profileSHA256':sha,'parameterReview':'PENDING','physicalCertification':False,
            'completeCaseExecuted':False,'domainAdmission':False,
            'totals':{k:float(expected[-1][k]) for k in ('importedKWh','exportedKWh')}}
