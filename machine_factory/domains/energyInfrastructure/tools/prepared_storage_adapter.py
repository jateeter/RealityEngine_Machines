"""Trusted local speculative solve, then bounded fenced commit; no restored authority."""
from contextlib import nullcontext
import hashlib
import json
import sqlite3
import threading
from durable_storage import ROOT, MAX_BYTES, encode, evaluate, private_path
from protected_storage_adapter import ProtectedStorageAdapter


def source_snapshot():
    raw = (ROOT/'asset-manifest.json').read_bytes()
    manifest = json.loads(raw)
    pins = {'asset-manifest.json':hashlib.sha256(raw).hexdigest()}
    for entry in manifest['files']:
        path = ROOT/entry['path']
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(ROOT.resolve()):
            raise ValueError('Prepared source path escaped package')
        body = path.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        if len(body) != entry['bytes'] or digest != entry['sha256']:
            raise ValueError('Prepared source package changed')
        pins[entry['path']] = digest
    return pins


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
            result = self.relay.evaluate(self._samples(), command, self._clock())
            self.protection_results.append(result)
            return result['allowSimulatedDispatch'] and authorize() is True
        interlock = getattr(self.relay, 'execution_interlock', None)
        with nullcontext() if interlock is None else interlock():
            with nullcontext() if self._authority_fence is None else self._authority_fence():
                path = private_path(self.store.path.parent)
                if not path.is_file(): raise ValueError('Prepared plant missing; no reseed')
                conn = sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, timeout=0, isolation_level=None)
                try:
                    self.store._configure(conn)
                    conn.execute('BEGIN IMMEDIATE')
                    rows = conn.execute('SELECT id,payload,digest FROM journal').fetchall()
                    if (len(rows)!=1 or rows[0][0]!=1 or rows[0][1]!=before
                            or rows[0][2]!=hashlib.sha256(before.encode()).hexdigest()):
                        raise ValueError('Prepared plant prefix changed')
                    if source_snapshot()!=pins or not protected():
                        raise ValueError('Prepared source or authority refused before commit preparation')
                    conn.execute('UPDATE journal SET payload=?,digest=? WHERE id=1',
                                 (after,hashlib.sha256(after.encode()).hexdigest()))
                    if source_snapshot()!=pins or not protected():
                        raise ValueError('Prepared source or authority refused before commit')
                    conn.commit()
                finally:
                    conn.close()  # Any exception rolls back the speculative UPDATE.
        receipt = json.loads(receipt_bytes)
        return {'beforeStateSHA256':command['expectedStateSHA256'],
                'receipt':receipt,'after':json.loads(receipt_bytes)['observation']}
