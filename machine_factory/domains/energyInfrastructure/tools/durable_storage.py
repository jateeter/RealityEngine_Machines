#!/usr/bin/env python3
"""Crash-recoverable local simulation journal; no peer, device or operating authority.

SQLite FULL-synchronous transactions checkpoint the existing source-bound Node
simulator. An existing store never reseeds missing, corrupt or source-drifted
history. Hashes are consistency checks, not authentication or rollback defense.
"""
from __future__ import annotations

import hashlib
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
MAX_BYTES = 1048576
BRIDGE = """
import fs from 'node:fs';
import {StorageExecutionJournal} from './storage_execution_journal.mjs';
const x=JSON.parse(fs.readFileSync(0,'utf8'));
const j=x.operation==='CREATE'?new StorageExecutionJournal(x.runId,undefined,x.initialization??null):StorageExecutionJournal.restore(x.journal);
if(x.operation!=='CREATE'&&j.export().runId!==x.runId)throw Error('Run identity mismatch');
let result;
switch(x.operation){
 case 'CREATE':case 'OBSERVE':result=j.observe();break;
 case 'STATE_TOKEN':result=j.stateToken();break;
 case 'STEP':result=j.step(x.payload);break;
 case 'FAULT':result=j.injectFault(x.payload);break;
 case 'CLOCK':result=j.advanceEvaluationClock(x.payload);break;
 case 'RISK':result=j.applyRiskAssessment(x.payload);break;
 case 'ELECTRICAL_FAULT':result=j.electricalFault(x.payload);break;
 case 'ELECTRICAL_TRIP':result=j.electricalTrip(x.payload);break;
 default:throw Error('Unsupported durable simulation operation');
}
// Replays return the original durable history; no duplicate journal append.
const journal=result.replayed?x.journal:j.export();
console.log(JSON.stringify({journal,result}));
"""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate stored journal field')
        result[key] = value
    return result


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def evaluate(run_id, operation, journal=None, payload=None, initialization=None):
    if operation not in ['CREATE', 'OBSERVE', 'STATE_TOKEN', 'STEP', 'FAULT', 'CLOCK', 'RISK','ELECTRICAL_FAULT','ELECTRICAL_TRIP']:
        raise ValueError('Unsupported durable simulation operation')
    body = encode({'runId': run_id, 'operation': operation, 'journal': journal, 'payload': payload, 'initialization': initialization})
    if len(body.encode()) > MAX_BYTES + 16384:
        raise ValueError('Durable simulation input bound exceeded')
    child = subprocess.run(['node', '--input-type=module', '-e', BRIDGE], cwd=TOOLS,
                           input=body, capture_output=True, text=True, timeout=30)
    if child.returncode:
        # No provider data, secret path or untrusted history in error text.
        raise ValueError('Source-bound simulator rejected the durable operation')
    if len(child.stdout.encode()) > 2 * MAX_BYTES:
        raise ValueError('Durable simulator output bound exceeded')
    return json.loads(child.stdout, object_pairs_hook=unique_object)


def private_path(directory, create=False):
    directory = Path(directory)
    if directory.is_symlink():
        raise ValueError('Store directory cannot be a symlink')
    if create:
        directory.mkdir(mode=0o700, parents=False, exist_ok=True)
    resolved = directory.resolve(strict=True)
    if resolved.is_relative_to(ROOT):
        raise ValueError('Runtime storage must stay outside the source package')
    s = resolved.stat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
        raise ValueError('Store directory must be owned by this user with mode 0700')
    path = resolved / 'simulation.sqlite3'
    if path.exists() or path.is_symlink():
        s = path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_uid != os.getuid() or s.st_mode & 0o077:
            raise ValueError('Store database must be a private regular file, never a link')
    return path


class DurableStorageStore:
    def __init__(self, directory, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}', run_id):
            raise ValueError('Invalid simulation run identity')
        self.path = private_path(directory)
        if not self.path.is_file():
            raise ValueError('Existing simulation store missing; explicit create required')
        self.run_id = run_id
        # Opening validates the stored history against the current source package.
        self.observe()

    @staticmethod
    def create(directory, run_id, initialization=None):
        if not isinstance(run_id, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}', run_id):
            raise ValueError('Invalid simulation run identity')
        path = private_path(directory, create=True)
        # Reserve this name exclusively; never replace an existing/partial store.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        journal = evaluate(run_id, 'CREATE', initialization=initialization)['journal']
        encoded = encode(journal)
        with closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as conn:
            DurableStorageStore._configure(conn)
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('CREATE TABLE journal (id INTEGER PRIMARY KEY CHECK (id=1), payload TEXT NOT NULL, digest TEXT NOT NULL)')
            conn.execute('INSERT INTO journal VALUES (1, ?, ?)', (encoded, hashlib.sha256(encoded.encode()).hexdigest()))
            conn.commit()
        return DurableStorageStore(directory, run_id)

    @staticmethod
    def _configure(conn):
        conn.execute('PRAGMA trusted_schema=OFF')
        conn.execute('PRAGMA synchronous=FULL')
        conn.execute('PRAGMA fullfsync=ON')
        conn.execute('PRAGMA checkpoint_fullfsync=ON')
        # DELETE journal mode avoids unbounded WAL state; SQLite handles crash rollback.
        if conn.execute('PRAGMA journal_mode=DELETE').fetchone()[0] != 'delete':
            raise ValueError('Unexpected SQLite journal mode')
        conn.execute('PRAGMA busy_timeout=0')

    def _operation(self, operation, payload=None, authorize=None):
        # The owner-private directory is the trust boundary; do not claim protection
        # from its owner replacing the database or rolling back a complete prefix.
        path = private_path(self.path.parent)
        if not path.is_file():
            raise ValueError('Existing simulation store missing; no reseed')
        uri = path.as_uri() + '?mode=rw'
        conn = sqlite3.connect(uri, uri=True, timeout=0, isolation_level=None)
        try:
            self._configure(conn)
            conn.execute('BEGIN IMMEDIATE')
            rows = conn.execute('SELECT id, payload, digest FROM journal').fetchall()
            if len(rows) != 1 or rows[0][0] != 1:
                raise ValueError('Incomplete durable history')
            _, encoded, expected = rows[0]
            if len(encoded.encode()) > MAX_BYTES or hashlib.sha256(encoded.encode()).hexdigest() != expected:
                raise ValueError('Stored simulation journal inconsistent or oversized')
            journal = json.loads(encoded, object_pairs_hook=unique_object)
            if authorize is not None and (operation != 'STEP' or authorize() is not True):
                raise ValueError('Simulation authority refused before evaluation')
            evaluated = evaluate(self.run_id, operation, journal, payload)
            next_encoded = encode(evaluated['journal'])
            if len(next_encoded.encode()) > MAX_BYTES:
                raise ValueError('Durable simulation journal bound exceeded')
            # Recheck after solver work, while the plant writer transaction is held.
            if authorize is not None and authorize() is not True:
                raise ValueError('Simulation authority refused before commit')
            if next_encoded != encoded:
                conn.execute('UPDATE journal SET payload=?,digest=? WHERE id=1',
                             (next_encoded, hashlib.sha256(next_encoded.encode()).hexdigest()))
            conn.commit()
            return evaluated
        finally:
            # An exception/abrupt process exit leaves the transaction uncommitted.
            conn.close()

    def observe(self):
        return self._operation('OBSERVE')['result']

    def export(self):
        return self._operation('OBSERVE')['journal']

    def state_token(self):
        return self._operation('STATE_TOKEN')['result']

    def step(self, request):
        if not isinstance(request, dict) or set(request) != {'id', 'storagePowerKw', 'expectedStateSHA256'}:
            raise ValueError('Durable steps require an explicit state-bound proposal')
        return self._operation('STEP', request)['result']

    def step_fenced(self, request, authorize):
        if not callable(authorize):
            raise ValueError('Trusted live authorization callback required')
        if not isinstance(request, dict) or set(request) != {'id', 'storagePowerKw', 'expectedStateSHA256'}:
            raise ValueError('Fenced steps require an explicit state-bound proposal')
        return self._operation('STEP', request, authorize)['result']

    def inject_fault(self, fault):
        return self._operation('FAULT', fault)['result']

    def advance_evaluation_clock(self, milliseconds):
        return self._operation('CLOCK', milliseconds)['result']

    def apply_risk_assessment(self, assessment):
        return self._operation('RISK', assessment)['result']
