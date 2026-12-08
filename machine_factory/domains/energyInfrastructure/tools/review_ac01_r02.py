#!/usr/bin/env python3
"""Exact nominal simulation timing assessment; confers no approval or authority."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def timing(delta_w, delay_ms, slew_w_s, tolerance_w, sample_ms):
    delta, delay, slew, tolerance, sample = map(F, (delta_w, delay_ms, slew_w_s, tolerance_w, sample_ms))
    if delta < 0 or delay < 0 or slew <= 0 or tolerance < 0 or sample <= 0:
        raise ValueError('Invalid response parameters')
    band = F(0) if delta <= tolerance else delay + (delta-tolerance)*1000/slew
    target = F(0) if delta == 0 else delay + delta*1000/slew
    ticks = band/sample
    first = ((ticks.numerator + ticks.denominator-1)//ticks.denominator)*sample
    return band, target, first


def exact(x):
    return {'numerator': str(x.numerator), 'denominator': str(x.denominator), 'decimal': float(x)}


def assess(root=ROOT):
    root = Path(root)
    read = lambda p: json.loads((root/p).read_text())
    request = read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest() != pin['sha256']:
            raise ValueError('Review source changed: '+pin['path'])
    p = read('assets/ac01-ramp-profile.json')
    s = read('assets/ac01-dispatch-scenario.json')
    previous = F(s['parameters']['previousStorageKw'])*1000
    rows = []
    for entry in s['schedule']:
        target = F(entry['storagePowerKw'])*1000
        band, arrival, first = timing(abs(target-previous), p['responseDelayMs'], p['slewRateWPerSecond'], p['settlingToleranceW'], p['samplePeriodMs'])
        rows.append({'step': entry['id'], 'deltaW': exact(abs(target-previous)), 'continuousBandEntryMs': exact(band), 'exactTargetMs': exact(arrival), 'firstSampleInBandMs': exact(first), 'deadlineMarginMs': exact(F(p['settlingDeadlineMs'])-first), 'withinDeadline': first <= p['settlingDeadlineMs'], 'observedWithinWindow': first <= p['observationWindowMs']})
        previous = target
    return {'kind': 'AC01_R02_TECHNICAL_ASSESSMENT_NOT_APPROVAL', 'worksheetSHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'inputSourcePinsSHA256': hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(), 'basis': 'Exact monotone piecewise-linear nominal simulation; no production response functions imported. First sampled band entry remains in band because the declared response is monotone and holds its target.', 'steps': rows, 'nominalTimingChecksPass': all(x['withinDeadline'] and x['observedWithinWindow'] for x in rows), 'minimumSampledDeadlineMarginMs': exact(min(F(x['deadlineMarginMs']['numerator'])/F(x['deadlineMarginMs']['denominator']) for x in rows)), 'limitations': ['Calculated simulation time is not measured host latency or a physical actuator qualification.', 'No overshoot or oscillation exists in this model by construction; intersample reasoning does not generalize to a different response model.', 'The 1e-6 W and 1e-9 kWh oracle tolerances are numerical comparison tolerances, not sensor accuracy.', 'Counterfactual tests of this worksheet do not constitute native execution or demonstrate native refusal gates.'], 'formalDisposition': 'PENDING_INDEPENDENT_REVIEW', 'signedCertificateIssued': False, 'completeCaseExecuted': False, 'controlAction': 'DENY', 'domainAdmission': False}


if __name__ == '__main__':
    print(json.dumps(assess(), indent=2))
