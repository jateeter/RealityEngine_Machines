"""Private durable TEST_ONLY relay latch and simulated breaker interlock."""
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import threading
from command_intent_store import digest
from durable_storage import private_path, DurableStorageStore
from independent_protection import IndependentProtection

TRIPS = {'VOLTAGE_OUT_OF_RANGE', 'FREQUENCY_OUT_OF_RANGE', 'STORED_ENERGY_OUT_OF_RANGE',
         'MEASURED_STORAGE_POWER_OUT_OF_RANGE', 'MEASURED_PCC_POWER_OUT_OF_RANGE'}


class DurableProtection(IndependentProtection):
    def __init__(self, directory, plant_binding):
        super().__init__()
        if not isinstance(plant_binding, str) or not re.fullmatch('[0-9a-f]{64}', plant_binding):
            raise ValueError('Explicit simulated plant binding required')
        self.plant_binding = plant_binding
        self.path = private_path(directory)
        if not self.path.is_file():
            raise ValueError('Protection store missing; no automatic reseed')
        self._contract = self.contract()
        self._lock = threading.RLock()
        self._held = None
        self.snapshot()

    def contract(self):
        root = Path(__file__).parent
        return digest({'profileSHA256': self._pin, 'sources': {
            name: hashlib.sha256((root/name).read_bytes()).hexdigest()
            for name in ['durable_protection.py', 'independent_protection.py']}})

    @classmethod
    def create(cls, directory, plant_binding):
        if not isinstance(plant_binding, str) or not re.fullmatch('[0-9a-f]{64}', plant_binding):
            raise ValueError('Explicit simulated plant binding required')
        relay = IndependentProtection()
        contract = cls.contract(relay)
        path = private_path(directory, create=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path, timeout=0, isolation_level=None)) as c:
            DurableStorageStore._configure(c)
            c.execute('BEGIN IMMEDIATE')
            c.execute("CREATE TABLE protection (id INTEGER PRIMARY KEY CHECK(id=1), binding TEXT NOT NULL, contract TEXT NOT NULL, breaker TEXT NOT NULL CHECK(breaker IN ('CLOSED','OPEN')), trips TEXT NOT NULL, last_evaluation INTEGER NOT NULL)")
            # Explicit generic startup fixture, not permission to energize anything.
            c.execute("INSERT INTO protection VALUES(1,?,?,'CLOSED','[]',-1)", (plant_binding, contract))
            c.commit()
        return cls(directory, plant_binding)

    def _connect(self):
        path = private_path(self.path.parent)
        if not path.is_file():
            raise ValueError('Protection store missing; no reseed')
        c = sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, timeout=0, isolation_level=None)
        try:
            DurableStorageStore._configure(c)
        except BaseException:
            c.close()
            raise
        return c

    def _load(self, c):
        rows = c.execute('SELECT id,binding,contract,breaker,trips,last_evaluation FROM protection').fetchall()
        if len(rows) != 1:
            raise ValueError('Incomplete protection state')
        slot, binding, contract, breaker, text, last = rows[0]
        if (slot != 1 or binding != self.plant_binding or contract != self._contract
                or not isinstance(text, str) or len(text) > 1024
                or type(last) is not int or not -1 <= last <= 2**53-1):
            raise ValueError('Protection binding, source or clock mismatch')
        trips = json.loads(text)
        if (not isinstance(trips, list) or any(not isinstance(v, str) or v not in TRIPS for v in trips)
                or trips != sorted(set(trips)) or breaker != ('OPEN' if trips else 'CLOSED')):
            raise ValueError('Protection latch/breaker state inconsistent')
        self._trips, self._last_evaluation = set(trips), last
        return {'kind': 'TEST_ONLY_SIMULATED_BREAKER_READBACK', 'position': breaker,
                'tripLatched': bool(trips), 'tripReasons': trips, 'lastEvaluationMs': last,
                'plantBindingSHA256': binding, 'contractSHA256': contract,
                'physicalOperationPerformed': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0}

    def _evaluate_and_store(self, c, sample, command, evaluation_ms):
        self._load(c)
        try:
            result = super()._evaluate(sample, command, evaluation_ms)
        except BaseException:
            # A malformed discretionary request cannot discard an already
            # detected local electrical fault. Persist the trip, then refuse.
            if self._trips:
                c.execute("UPDATE protection SET breaker='OPEN',trips=?,last_evaluation=? WHERE id=1",
                          (json.dumps(sorted(self._trips)), self._last_evaluation))
                c.commit()
            raise
        trips = sorted(self._trips)
        c.execute('UPDATE protection SET breaker=?,trips=?,last_evaluation=? WHERE id=1',
                  ('OPEN' if trips else 'CLOSED', json.dumps(trips), self._last_evaluation))
        breaker = self._load(c)
        if trips:
            # Persist OPEN before returning a trip demand. The caller's plant
            # transaction must then abort; no healthy permission can follow.
            c.commit()
        return {**result, 'breaker': breaker, 'allowSimulatedDispatch': result['allowSimulatedDispatch'] and breaker['position'] == 'CLOSED'}

    def evaluate(self, sample, command, evaluation_ms):
        if not self._lock.acquire(blocking=False):
            raise ValueError('Protection evaluation already in progress')
        try:
            if self._held is not None:
                if not self._held.in_transaction:
                    raise ValueError('Trip ended interlock; plant must abort')
                return self._evaluate_and_store(self._held, sample, command, evaluation_ms)
            with closing(self._connect()) as c:
                c.execute('BEGIN IMMEDIATE')
                result = self._evaluate_and_store(c, sample, command, evaluation_ms)
                c.commit()
                return result
        finally:
            self._lock.release()

    @contextmanager
    def execution_interlock(self):
        if not self._lock.acquire(blocking=False):
            raise ValueError('Protection interlock already in use')
        try:
            if self._held is not None:
                raise ValueError('Nested protection interlock refused')
            with closing(self._connect()) as c:
                c.execute('BEGIN IMMEDIATE')
                self._load(c)
                self._held = c
                try:
                    yield
                finally:
                    self._held = None
                    c.commit()
        finally:
            self._lock.release()

    def snapshot(self):
        with self._lock, closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            result = self._load(c)
            c.commit()
            return result
