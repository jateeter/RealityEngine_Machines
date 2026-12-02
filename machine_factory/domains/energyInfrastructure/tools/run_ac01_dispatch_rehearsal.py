#!/usr/bin/env python3
"""Independent arithmetic/readback checks for a partial TEST_ONLY AC01 path."""
import argparse
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
GAPS = ["Reviewed operating envelope and independent dynamic protection",
        "Authenticated command capability and durable execution/readback reconciliation",
        "Live native Source/PE/RE integration with simulated dispatch",
        "Time-based ramp, network constraints and continuous plant dynamics"]

def verify(data):
    def check(ok, message):
        if not ok:
            raise ValueError(message)
    check(data['kind'] == 'TEST_ONLY_AC01_DISPATCH_FIXTURE', 'Wrong fixture kind')
    events = data['events']
    check([e['id'] for e in events] == ['discharge', 'charge', 'idle', 'stale', 'limit', 'protection'], 'Missing/reordered scenario')
    check([e['power'] for e in events] == ['2', '-1', '0', '0', '9', '0'], 'Scenario power changed')
    energy = Decimal('5')
    imported, exported = 1000000, 100000
    previous = data['initial']
    check(Decimal(previous['storedEnergyKWh']) == energy, 'Opening energy mismatch')
    check(previous['energy']['rawImported'] == imported and previous['energy']['rawExported'] == exported, 'Opening counters mismatch')
    for i, event in enumerate(events):
        before, receipt, after = event['before'], event['receipt'], event['after']
        check(receipt['simulationOnly'] is True and receipt['controlAction'] == 'DENY' and receipt['behavioralCasesRun'] == 0, 'Invalid authority claim')
        check(receipt['observation'] == after, 'Receipt differs from subsequent readback')
        if i != 5:
            check(before == previous, 'Unexpected inter-step state change')
        else:
            check(before['faults'] == ['PROTECTION_BLOCKED'], 'Missing protection fault')
            check(before['storedEnergyKWh'] == previous['storedEnergyKWh'] and before['energy'] == previous['energy'], 'Protection injection changed plant')
        check(receipt['applied'] is (i < 3) and receipt['replayed'] is False, 'Dispatch decision mismatch')
        if i < 3:
            watts = int(Decimal(event['power']) * 1000)
            power = Decimal(event['power'])
            energy += -power * Decimal('.25') / Decimal('.8') if power >= 0 else -power * Decimal('.25') * Decimal('.9')
            net = 2000 - watts
            imported += max(net, 0) * 25
            exported += max(-net, 0) * 25
            check(receipt['stateBinding']['matched'] is True, 'Fresh state binding refused')
            check(after['power']['rawValue'] == net and after['power']['scaleExponent'] == 0, 'PCC power oracle mismatch')
            check(receipt['meterInterval'] is not None, 'Applied interval missing')
            check(datetime.fromisoformat(after['observedAt'].replace('Z', '+00:00')) - datetime.fromisoformat(before['observedAt'].replace('Z', '+00:00')) == timedelta(seconds=900), 'Plant time advance mismatch')
            check(after['stateRevision'] == 'sim.' + str(int(before['stateRevision'].split('.')[1]) + 1), 'Plant revision mismatch')
        else:
            check(after == before and receipt['meterInterval'] is None, 'Denied request changed plant or emitted energy')
            check(not receipt['screen']['eligibleForFurtherSimulation'], 'Denied request eligible')
            if i == 3:
                check(receipt['stateBinding']['matched'] is False and 'EXPECTED_STATE_CHANGED' in receipt['screen']['reasons'], 'Stale state not detected')
        check(Decimal(after['storedEnergyKWh']) == energy, 'Independent energy oracle mismatch')
        check(after['energy']['rawImported'] == imported and after['energy']['rawExported'] == exported and after['energy']['scaleExponent'] == -2, 'Independent meter counter oracle mismatch')
        previous = after
    return {'schemaVersion': '1.0.0', 'kind': 'TEST_ONLY_AC01_DISPATCH_REHEARSAL',
            'result': 'PASS', 'acceptanceCase': 'AC01', 'acceptanceStatus': 'NOT_RUN',
            'behavioralCasesRun': 0, 'controlAction': 'DENY', 'simulationOnly': True,
            'appliedSteps': 3, 'deniedSteps': 3, 'independentOracle': 'PYTHON_DECIMAL_FIXED_HELD_INTERVAL',
            'finalStoredEnergyKWh': str(energy), 'remainingAcceptanceGaps': GAPS,
            'traceSHA256': hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}

def run():
    process = subprocess.run(['node', str(ROOT/'tools/ac01_dispatch_fixture.mjs')], capture_output=True, text=True, timeout=30, check=True)
    data = json.loads(process.stdout)
    report = verify(data)
    report['sourcePins'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), ROOT/'tools/ac01_dispatch_fixture.mjs', ROOT/'asset-manifest.json']}
    return {'report': report, 'trace': data}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only', action='store_true', required=True)
    parser.parse_args()
    print(json.dumps(run(), indent=2))
