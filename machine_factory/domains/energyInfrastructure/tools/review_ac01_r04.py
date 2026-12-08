#!/usr/bin/env python3
"""R04 exact counter arithmetic audit; not physical measurement uncertainty."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
QUANTUM=F(1,100000)  # kWh; 0.01 Wh
ROUNDING_HALF_RAW=F(1,2000000)


def floor_counter(energy):
    raw=F(energy)/QUANTUM
    return raw.numerator//raw.denominator


def interval_error(start,end):
    return (floor_counter(end)-floor_counter(start))*QUANTUM-(F(end)-F(start))


def exact(x):
    x=F(x)
    return {'numerator':str(x.numerator),'denominator':str(x.denominator),'decimal':float(x)}


def assess(root=ROOT):
    root=Path(root);read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    profile=read('assets/meter-energy-profile.json');opening=read('assets/storage-device-opening-profile.json')
    block=bytes.fromhex(opening['meterEndpoint']['blockHex'])
    sf=int.from_bytes(block[profile['points']['TotWh_SF']['offset']*2:profile['points']['TotWh_SF']['offset']*2+2],'big',signed=True)
    if sf!=-2:raise ValueError('Nominal 0.01 Wh counter basis changed')
    # Existing network oracle supplies nominal quantities; the counter audit is independent.
    from ac01_electrical import expectations
    references=expectations();rows=[];totals={}
    for point,field in [('TotWhImp','importedKWh'),('TotWhExp','exportedKWh')]:
        at=profile['points'][point]['offset']*2;base=int.from_bytes(block[at:at+4],'big')
        previous=F(0);errors=[];raws=[base]
        for row in references:
            energy=F(row[field]);raw=base+floor_counter(energy)
            error=interval_error(previous,energy);errors.append(error);raws.append(raw)
            rows.append({'step':row['step'],'point':point,'closingRawIdealFloor':raw,'intervalErrorKWh':exact(error),'withinOneQuantum':abs(error)<QUANTUM,'withinAcc32':0<raw<=0xffffffff})
            previous=energy
        total_error=(raws[-1]-raws[0])*QUANTUM-previous
        totals[point]={'networkOracleKWh':exact(previous),'idealCounterDeltaKWh':exact((raws[-1]-raws[0])*QUANTUM),'errorKWh':exact(total_error),'intervalErrorsTelescope':sum(errors)==total_error,'noOverflow':all(0<x<=0xffffffff for x in raws)}
    additional=['assets/meter-energy-profile.json','assets/storage-device-opening-profile.json','tools/evaluate_meter_interval.mjs','tools/durable_ramp_simulator.mjs']
    return {'kind':'AC01_R04_QUANTIZATION_STUDY_NOT_APPROVAL','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'additionalSourceHashes':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in additional},'basis':'Existing Python electrical oracle quantities, independently audited using rational ideal-floor arithmetic. Not a new electrical solve or actual wire capture.','counterQuantumKWh':exact(QUANTUM),'oneQuantumJ':36,'roundToSixRawPlacesHalfQuantumKWh':exact(ROUNDING_HALF_RAW*QUANTUM),'conservativeDirectionalIntervalQuantizationBoundKWh':exact(QUANTUM*(1+2*ROUNDING_HALF_RAW)),'conservativeNetIntervalQuantizationBoundKWh':exact(2*QUANTUM*(1+2*ROUNDING_HALF_RAW)),'rows':rows,'totals':totals,'checksPass':all(x['withinOneQuantum'] and x['withinAcc32'] for x in rows) and all(x['intervalErrorsTelescope'] and x['noOverflow'] for x in totals.values()),'measurementAccuracyKnown':False,'clockAlignmentUncertaintyKnown':False,'physicalUncertaintyBudgetComplete':False,'carbonIntensity':None,'carbonStatus':'NOT_COMPUTED_NO_QUALIFIED_TIME_LOCATION_BOUNDARY_MATCHED_FACTOR','formalDisposition':'PENDING_INDEPENDENT_REVIEW','signedCertificateIssued':False,'completeCaseExecuted':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__':print(json.dumps(assess(),indent=2))
