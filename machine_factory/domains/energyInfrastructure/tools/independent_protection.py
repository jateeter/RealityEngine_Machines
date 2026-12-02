"""Independent discrete-sample TEST_ONLY relay; no physical trip or reset API."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import threading

ROOT = Path(__file__).resolve().parents[1]
NUMBERS = ('minVoltageV maxVoltageV minFrequencyHz maxFrequencyHz capacityKWh reserveKWh '
           'maxChargeKw maxDischargeKw maxStepKw maxImportKw maxExportKw criticalDemandKw '
           'otherDemandKw pvGenerationKw chargeEfficiency dischargeEfficiency intervalHours').split()
SAMPLE_FIELDS = set(('observedAtMs stateSHA256 quality voltageV frequencyHz storedEnergyKWh '
                     'storagePowerKw pccImportKw controllerAvailable communicationsAvailable').split())


def decimal(value):
    if not isinstance(value, str) or not re.fullmatch(r'-?(0|[1-9][0-9]{0,5})(\.[0-9]{1,6})?', value):
        raise ValueError('Expected bounded decimal string')
    return Decimal(value)


class IndependentProtection:
    def __init__(self):
        data = (ROOT/'assets/generic-protection-profile.json').read_bytes()
        profile = json.loads(data)
        expected = set(NUMBERS) | {'schemaVersion', 'kind', 'revision', 'engineeringReview',
                    'voltageUnit', 'frequencyUnit', 'powerUnit', 'energyUnit', 'maxSampleAgeMs', 'controlAction'}
        if (set(profile) != expected or profile['schemaVersion'] != '1.0.0'
                or profile['kind'] != 'TEST_ONLY_GENERIC_PROTECTION_PROFILE'
                or profile['engineeringReview'] != 'PENDING' or profile['controlAction'] != 'DENY'
                or [profile[k] for k in ['voltageUnit', 'frequencyUnit', 'powerUnit', 'energyUnit']] != ['V', 'Hz', 'kW', 'kWh']
                or type(profile['maxSampleAgeMs']) is not int or not 1 <= profile['maxSampleAgeMs'] <= 2000):
            raise ValueError('Invalid generic protection profile')
        self._limits = {key: decimal(profile[key]) for key in NUMBERS}
        p = self._limits
        if (any(value < 0 for value in p.values()) or not 0 < p['minVoltageV'] < p['maxVoltageV']
                or not 0 < p['minFrequencyHz'] < p['maxFrequencyHz']
                or not p['reserveKWh'] < p['capacityKWh']
                or not 0 < p['chargeEfficiency'] <= 1 or not 0 < p['dischargeEfficiency'] <= 1
                or not 0 < p['intervalHours'] <= Decimal('.25')):
            raise ValueError('Invalid generic protection limits')
        self._max_age = profile['maxSampleAgeMs']
        self._pin = hashlib.sha256(data).hexdigest()
        self._trips = set()
        self._last_evaluation = -1
        self._lock = threading.Lock()

    def evaluate(self, sample, command, evaluation_ms):
        with self._lock:
            return self._evaluate(sample, command, evaluation_ms)

    def _evaluate(self, sample, command, evaluation_ms):
        reasons = []
        def hold(reason):
            reasons.append(reason)
        if type(evaluation_ms) is not int or not 0 <= evaluation_ms <= 2**53-1:
            raise ValueError('Invalid protection evaluation clock')
        if evaluation_ms < self._last_evaluation:
            hold('EVALUATION_CLOCK_REGRESSED')
        self._last_evaluation = max(evaluation_ms, self._last_evaluation)
        if not isinstance(sample, dict) or set(sample) != SAMPLE_FIELDS:
            raise ValueError('Unsupported protection sample')
        if not isinstance(command, dict) or set(command) != {'id', 'storagePowerKw', 'expectedStateSHA256'}:
            raise ValueError('Unsupported protection command')
        if (type(sample['observedAtMs']) is not int or not 0 <= sample['observedAtMs'] <= 2**53-1
                or type(sample['controllerAvailable']) is not bool or type(sample['communicationsAvailable']) is not bool
                or sample['quality'] not in ['GOOD', 'UNKNOWN']
                or not isinstance(sample['stateSHA256'], str) or not re.fullmatch('[0-9a-f]{64}', sample['stateSHA256'])
                or not isinstance(command['expectedStateSHA256'], str) or not re.fullmatch('[0-9a-f]{64}', command['expectedStateSHA256'])):
            raise ValueError('Invalid protection sample identity/quality')
        if sample['stateSHA256'] != command['expectedStateSHA256']:
            hold('SENSOR_STATE_BINDING_MISMATCH')
        if not 0 <= evaluation_ms-sample['observedAtMs'] <= self._max_age:
            hold('SENSOR_TIME_UNTRUSTED')
        if sample['quality'] != 'GOOD':
            hold('SENSOR_UNKNOWN')
        if not sample['controllerAvailable'] or not sample['communicationsAvailable']:
            hold('DISCRETIONARY_CONTROL_UNAVAILABLE')
        p = self._limits
        predicted = None
        # Unknown/stale readings never become numeric predictions or new trip assertions.
        usable = sample['quality'] == 'GOOD' and 0 <= evaluation_ms-sample['observedAtMs'] <= self._max_age and evaluation_ms == self._last_evaluation and sample['stateSHA256'] == command['expectedStateSHA256']
        if usable:
            voltage, frequency, energy, previous, meter = [decimal(sample[k]) for k in ['voltageV', 'frequencyHz', 'storedEnergyKWh', 'storagePowerKw', 'pccImportKw']]
            if not p['minVoltageV'] <= voltage <= p['maxVoltageV']:
                self._trips.add('VOLTAGE_OUT_OF_RANGE')
            if not p['minFrequencyHz'] <= frequency <= p['maxFrequencyHz']:
                self._trips.add('FREQUENCY_OUT_OF_RANGE')
            if not 0 <= energy <= p['capacityKWh']:
                self._trips.add('STORED_ENERGY_OUT_OF_RANGE')
            if not -p['maxChargeKw'] <= previous <= p['maxDischargeKw']:
                self._trips.add('MEASURED_STORAGE_POWER_OUT_OF_RANGE')
            if not -p['maxExportKw'] <= meter <= p['maxImportKw']:
                self._trips.add('MEASURED_PCC_POWER_OUT_OF_RANGE')
            demand = p['criticalDemandKw'] + p['otherDemandKw'] - p['pvGenerationKw']
            if meter != demand-previous:
                hold('INCONSISTENT_POWER_READBACK')
            power = decimal(command['storagePowerKw'])
            next_energy = energy-power*p['intervalHours']/p['dischargeEfficiency'] if power >= 0 else energy-power*p['intervalHours']*p['chargeEfficiency']
            net = demand-power
            if not -p['maxChargeKw'] <= power <= p['maxDischargeKw']:
                hold('REQUESTED_POWER_LIMIT')
            if abs(power-previous) > p['maxStepKw']:
                hold('REQUESTED_STEP_LIMIT')
            if not p['reserveKWh'] <= energy <= p['capacityKWh'] or not p['reserveKWh'] <= next_energy <= p['capacityKWh']:
                hold('REQUESTED_ENERGY_RESERVE_OR_CAPACITY')
            if not -p['maxExportKw'] <= net <= p['maxImportKw']:
                hold('REQUESTED_PCC_LIMIT')
            predicted = {'nextStoredEnergyKWh': str(next_energy), 'netImportKw': str(net)}
        reasons = sorted(set(reasons) | self._trips)
        state = 'TRIPPED' if self._trips else 'HOLD' if reasons else 'HEALTHY'
        return {'kind': 'TEST_ONLY_INDEPENDENT_PROTECTION_RESULT', 'state': state,
                'allowSimulatedDispatch': state == 'HEALTHY', 'reasons': reasons,
                'predicted': predicted, 'profileSHA256': self._pin,
                'tripLatched': bool(self._trips), 'localTripDemand': bool(self._trips),
                'physicalTripPerformed': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0}
