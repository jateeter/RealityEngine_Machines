"""Private single-command TEST_ONLY intent fence; no rollback-proof authority."""
from contextlib import closing
import hashlib
import json
import os
import sqlite3
from durable_storage import private_path, DurableStorageStore


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


class CommandIntentStore:
    """A committed reservation is never cleared or reused, including after crash.

    Acknowledgement records the exact checked readback. PENDING never means the
    plant did not execute. Reopening permits inspection, not resubmission.
    Owner-private SQLite storage is not protected from owner rollback/replacement.
    """
    def __init__(self, directory, scope):
        if not isinstance(scope, str) or len(scope) != 64 or any(c not in '0123456789abcdef' for c in scope):
            raise ValueError('Invalid command owner scope')
        self.path = private_path(directory)
        self.scope = scope
        if not self.path.is_file():
            raise ValueError('Command intent store missing; no automatic reseed')
        self.inspect()

    @classmethod
    def create(cls, directory, scope):
        if not isinstance(scope, str) or len(scope) != 64 or any(c not in '0123456789abcdef' for c in scope):
            raise ValueError('Invalid command owner scope')
        path = private_path(directory, create=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as db:
            DurableStorageStore._configure(db)
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE scope (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')
            db.execute('INSERT INTO scope VALUES(1,?)', (scope,))
            db.execute("CREATE TABLE intent (id INTEGER PRIMARY KEY CHECK(id=1), command TEXT NOT NULL, command_sha TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('PENDING','ACKNOWLEDGED')), receipt TEXT, receipt_sha TEXT)")
            db.commit()
        return cls(directory, scope)

    def _operation(self, operation, command=None, receipt=None):
        path = private_path(self.path.parent)
        if not path.is_file():
            raise ValueError('Command intent store missing; no reseed')
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, isolation_level=None, timeout=0)) as db:
            DurableStorageStore._configure(db)
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT id,value FROM scope').fetchall() != [(1, self.scope)]:
                raise ValueError('Command intent owner scope mismatch')
            rows = db.execute('SELECT id,command,command_sha,state,receipt,receipt_sha FROM intent').fetchall()
            if len(rows) > 1:
                raise ValueError('Invalid command intent count')
            row = rows[0] if rows else None
            if row:
                slot, text, sha, state, saved, saved_sha = row
                if (slot != 1 or len(text) > 2048 or digest(json.loads(text)) != sha
                        or state not in ['PENDING', 'ACKNOWLEDGED']
                        or (state == 'PENDING' and (saved is not None or saved_sha is not None))
                        or (state == 'ACKNOWLEDGED' and (not isinstance(saved, str) or len(saved) > 65536 or digest(json.loads(saved)) != saved_sha))):
                    raise ValueError('Inconsistent command intent')
            if operation == 'RESERVE':
                if row:
                    raise ValueError('Command slot consumed; reconcile before any new scope')
                text = encode(command)
                if len(text) > 2048:
                    raise ValueError('Command intent too large')
                db.execute("INSERT INTO intent VALUES(1,?,?,'PENDING',NULL,NULL)", (text, digest(command)))
            elif operation == 'ACKNOWLEDGE':
                if not row or row[3] != 'PENDING' or row[2] != digest(command):
                    raise ValueError('No matching pending command')
                text = encode(receipt)
                if len(text) > 65536:
                    raise ValueError('Command receipt too large')
                db.execute("UPDATE intent SET state='ACKNOWLEDGED',receipt=?,receipt_sha=? WHERE id=1", (text, digest(receipt)))
            elif operation not in ['INSPECT', 'COMMAND']:
                raise ValueError('Unsupported command intent operation')
            db.commit()
            if operation == 'COMMAND':
                return None if not row else json.loads(row[1])
            return None if not row else {'commandSHA256': row[2], 'state': row[3], 'receiptSHA256': row[5]}

    def reserve(self, command):
        self._operation('RESERVE', command)

    def acknowledge(self, command, receipt):
        self._operation('ACKNOWLEDGE', command, receipt)

    def inspect(self):
        return self._operation('INSPECT')

    def command(self):
        return self._operation('COMMAND')
