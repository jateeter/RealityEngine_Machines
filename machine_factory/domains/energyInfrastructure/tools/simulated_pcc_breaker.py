"""TEST_ONLY delayed contact model; never an actuator for physical equipment."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SimulatedPccBreaker:
    def __init__(self):
        data = (ROOT/'assets/generic-pcc-breaker-model.json').read_bytes()
        self.profile = json.loads(data)
        self.pin = hashlib.sha256(data).hexdigest()
        if (self.profile['initialPosition'] != 'OPEN'
                or any(type(self.profile[k]) is not int or not 1 <= self.profile[k] <= 500
                       for k in ['openLatencyMs', 'closeLatencyMs'])
                or self.profile['engineeringReview'] != 'PENDING' or self.profile['controlAction'] != 'DENY'):
            raise ValueError('Unsupported unreviewed simulation profile')
        self.position = 'OPEN'
        self.pending = None
        self.time = -1
        self.trip = False
        self.close_permitted = False
        self.fault = None

    def advance(self, now, *, trip, close_permitted, fault=None):
        if type(now) is not int or not 0 <= now <= 2**53-1 or now <= self.time:
            raise ValueError('Strict monotonic simulated actuator clock required')
        if type(trip) is not bool or type(close_permitted) is not bool or fault not in {None, 'STUCK_CLOSED', 'STUCK_OPEN'}:
            raise ValueError('Malformed simulated actuator interlock')
        self.time, self.close_permitted, self.fault = now, close_permitted, fault
        self.trip = self.trip or trip
        if self.pending and self.pending['position'] == 'CLOSED' and (self.trip or not close_permitted):
            self.pending = None
        if self.pending and now >= self.pending['dueAtMs']:
            desired = self.pending['position']
            if not ((desired == 'OPEN' and fault == 'STUCK_CLOSED') or (desired == 'CLOSED' and fault == 'STUCK_OPEN')):
                self.position = desired
            self.pending = None
        return self.readback()

    def command(self, intent, now):
        if now != self.time or type(now) is not int:
            raise ValueError('Command must follow this tick readback/interlock evaluation')
        if intent not in {'OPEN', 'CLOSE', 'KEEP_CLOSED'}:
            raise ValueError('Unsupported simulated breaker intent')
        if (intent == 'CLOSE' and (self.trip or not self.close_permitted)) or (intent == 'KEEP_CLOSED' and self.trip):
            raise ValueError('Local simulated close interlock refused')
        if intent == 'KEEP_CLOSED':
            if self.position != 'CLOSED' or self.pending:
                raise ValueError('Keep-closed cannot substitute for a close/readback sequence')
            return self.readback()
        desired = 'OPEN' if intent == 'OPEN' else 'CLOSED'
        if desired == self.position:
            # An OPEN observation while a close is pending must cancel that close.
            if desired == 'OPEN':
                self.pending = None
        elif not self.pending or self.pending['position'] != desired:
            delay = self.profile['openLatencyMs' if desired == 'OPEN' else 'closeLatencyMs']
            self.pending = {'position': desired, 'dueAtMs': now + delay}
        return self.readback()

    def readback(self):
        return {'kind': 'TEST_ONLY_SIMULATED_PCC_CONTACT_READBACK', 'position': self.position,
                'effectiveIsolation': 'OPEN' if self.trip or self.position == 'OPEN' else 'CLOSED',
                'protectionSeriesContact': 'OPEN' if self.trip else 'CLOSED',
                'pending': dict(self.pending) if self.pending else None, 'observedAtMs': self.time,
                'modelSHA256': self.pin, 'physicalOperationPerformed': False, 'controlAction': 'DENY'}
