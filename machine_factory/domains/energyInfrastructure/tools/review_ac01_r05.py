#!/usr/bin/env python3
"""Analytical R05 trip timing and finite stored-energy service budget."""
import hashlib
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def assess(root=ROOT):
    root=Path(root);read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    p=read('assets/ac01-electrical-profile.json');relay=read('assets/generic-protection-profile.json')
    # End of nominal schedule: storage is zero and grid is initially connected.
    demand=p['criticalDemandW']+p['otherDemandW'];net=demand-p['pvPowerW'];r=p['lineResistancePerPhaseOhm']/3
    vg=p['gridPhaseVoltageV'];voltage=(vg+math.sqrt(vg*vg-4*r*net))/2
    usable=p['equivalentBusCapacitanceF']*(voltage**2-p['underVoltageLoadCutoffV']**2)/2
    support_ms=usable/demand*1000
    isolation_ms=min(p['seriesProtectionOpenLatencyMs'],p['openLatencyMs'])
    continuous_cutoff_ms=isolation_ms+support_ms
    discrete_cutoff_ms=isolation_ms+math.ceil(support_ms)
    window=p['postTripObservationMs'];unserved=max(0,window-discrete_cutoff_ms)/1000*demand/3600
    threshold=float(relay['maxFrequencyHz']);final_grid=61;initial=p['gridFrequencyHz'];tau=p['pllTimeConstantSeconds']
    threshold_ms=-tau*math.log((final_grid-threshold)/(final_grid-initial))*1000
    end_frequency=final_grid+(initial-final_grid)*math.exp(-.1/tau)
    additional=['assets/generic-protection-profile.json','assets/generic-pcc-breaker-model.json','tools/independent_protection.py','tools/durable_protection.py','tools/electrical_network.mjs']
    checks={'stimulusExceedsUpperThresholdAt100ms':end_frequency>threshold,'seriesIsolationPrecedesMechanicalContact':p['seriesProtectionOpenLatencyMs']<p['openLatencyMs'],'capacitorServiceEndsWithinWindow':0<continuous_cutoff_ms<window,'loadNotContinuouslyServed':unserved>0}
    return {'kind':'AC01_R05_ANALYTICAL_REVIEW_NOT_APPROVAL','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'additionalSourceHashes':{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in additional},'basis':'Pinned nominal final connected equilibrium, analytical first-order frequency tracker, capacitor constant-power discharge and 1 ms load-release stepping; no production solver imports.','frequencyThresholdCrossingMs':threshold_ms,'frequencyAfter100msHz':end_frequency,'relayEvaluatedAfterStimulusMs':100,'endToEndWallClockTripBoundEstablished':False,'seriesIsolationAfterTripMs':p['seriesProtectionOpenLatencyMs'],'mechanicalOpenAfterTripMs':p['openLatencyMs'],'initialPhaseVoltageV':voltage,'usableCapacitorEnergyJ':usable,'constantPowerServiceAfterIsolationMs':support_ms,'continuousCutoffAfterTripMs':continuous_cutoff_ms,'discreteCutoffAfterTripMs':discrete_cutoff_ms,'totalUnservedEnergyWhAtWindowEnd':unserved,'criticalUnservedEnergyWhAtWindowEnd':unserved*p['criticalDemandW']/demand,'oneStepServiceAccountingBoundJ':demand*.001,'checks':checks,'checksPass':all(checks.values()),'assumptions':['Healthy separately opening series contact; physical independence and common-cause failure not established.','Grid-following DER is disabled on isolation; no grid-forming or black-start service.','Connected pre-isolation 5 ms uses the held starting voltage in the trip model, not a fresh transient solve.','Model grants one full millisecond of load service on the crossing step and clamps energy at cutoff; this is a discrete approximation.','Frequency becomes UNKNOWN on isolation; no certified island frequency is inferred.'],'formalDisposition':'PENDING_INDEPENDENT_REVIEW','signedCertificateIssued':False,'completeCaseExecuted':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__':print(json.dumps(assess(),indent=2))
