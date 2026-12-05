"""Trusted local speculative solve, then bounded fenced commit; no restored authority."""
from contextlib import nullcontext
import hashlib
import json
import sqlite3
import threading
from durable_storage import ROOT, MAX_BYTES, encode, evaluate, private_path
from protected_storage_adapter import ProtectedStorageAdapter


from pinned_package_fence import source_snapshot
from native_boundary_timing import span


class PreparedProtectedStorageAdapter(ProtectedStorageAdapter):
    """One-use in-memory candidate. Preparation cannot write the plant or grant authority.

    Owner-private memory/files are the trust boundary, as for the existing adapter.
    No externally supplied candidate, durable prepared capability or retry API exists.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._plan_lock = threading.Lock()
        self._prepared = None
        self._consumed = False
        self.transaction_audit = []
        self.boundary_timing = []

    def prepare(self, command):
        with self._plan_lock:
            if self._prepared is not None or self._consumed:
                raise ValueError('Prepared adapter cannot be reused')
            command = json.loads(encode(command))
            pins = source_snapshot()
            before = self.store.export()  # Full source-bound reconstruction, no write.
            candidate = evaluate(self.store.run_id, 'STEP', before, command)
            receipt = candidate['result']
            if (not receipt['applied'] or receipt['replayed']
                    or receipt['stateBinding']['matched'] is not True
                    or receipt['controlAction'] != 'DENY' or not receipt['simulationOnly']):
                raise ValueError('Speculative candidate refused')
            if source_snapshot() != pins:
                raise ValueError('Prepared source changed during solve')
            before_bytes, after_bytes = encode(before), encode(candidate['journal'])
            if len(after_bytes.encode()) > MAX_BYTES:
                raise ValueError('Prepared journal too large')
            # Immutable strings sever all caller-owned mutable references.
            self._prepared = (encode(command), before_bytes, after_bytes, encode(receipt), pins)

    def execute(self, command, authorize):
        with self._plan_lock:
            if self._prepared is None or self._consumed or not callable(authorize):
                raise ValueError('Fresh prepared adapter and trusted authorizer required')
            self._consumed = True
            expected, before, after, receipt_bytes, pins = self._prepared
        command = json.loads(encode(command))
        if encode(command) != expected:
            raise ValueError('Prepared command differs; no retry')
        self.protection_results = []
        def protected():
            with span(self.boundary_timing,'signed-source'):
                sample=self._samples()
            with span(self.boundary_timing,'relay'):
                result = self.relay.evaluate(sample, command, self._clock())
            self.protection_results.append(result)
            if not result['allowSimulatedDispatch']:return False
            with span(self.boundary_timing,'native-authorization'):
                return authorize() is True
        interlock = getattr(self.relay, 'execution_interlock', None)
        with nullcontext() if interlock is None else interlock():
            with nullcontext() if self._authority_fence is None else self._authority_fence():
                path = private_path(self.store.path.parent)
                if not path.is_file(): raise ValueError('Prepared plant missing; no reseed')
                conn = sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, timeout=0, isolation_level=None)
                try:
                    self.store._configure(conn)
                    conn.execute('BEGIN IMMEDIATE')
                    self.transaction_audit.append({'event':'BEGIN'})
                    rows = conn.execute('SELECT id,payload,digest FROM journal').fetchall()
                    if (len(rows)!=1 or rows[0][0]!=1 or rows[0][1]!=before
                            or rows[0][2]!=hashlib.sha256(before.encode()).hexdigest()):
                        raise ValueError('Prepared plant prefix changed')
                    self.transaction_audit[-1]['beforeJournalSHA256']=rows[0][2]
                    if source_snapshot()!=pins or not protected():
                        raise ValueError('Prepared source or authority refused before commit preparation')
                    conn.execute('UPDATE journal SET payload=?,digest=? WHERE id=1',
                                 (after,hashlib.sha256(after.encode()).hexdigest()))
                    candidate_sha=hashlib.sha256(after.encode()).hexdigest()
                    if conn.execute('SELECT payload,digest FROM journal WHERE id=1').fetchone()!=(after,candidate_sha):
                        raise ValueError('Speculative plant update readback differs')
                    self.transaction_audit.append({'event':'CANDIDATE_UPDATED','candidateSHA256':candidate_sha,'transactionReadbackMatched':True})
                    if source_snapshot()!=pins or not protected():
                        raise ValueError('Prepared source or authority refused before commit')
                    conn.commit()
                    self.transaction_audit.append({'event':'COMMITTED'})
                finally:
                    pending=conn.in_transaction
                    conn.close()  # Any exception rolls back the speculative UPDATE.
                    if pending:self.transaction_audit.append({'event':'ROLLED_BACK'})
        receipt = json.loads(receipt_bytes)
        return {'beforeStateSHA256':command['expectedStateSHA256'],
                'receipt':receipt,'after':json.loads(receipt_bytes)['observation']}
