"""TEST_ONLY utility requests: signed scope, bounded age and durable one-use intake.

Intake is deliberately separate from plant commit. A crash after consumption
requires reconciliation; it never permits an automatic command retry.
"""
import base64
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import ssl
import tempfile

from ac01_dispatch import load_scenario
from durable_storage import ROOT, DurableStorageStore, private_path
from simulator_evidence import command, encoded

CANDIDATE = 'candidate-machines/ENI_EXT_ObservationQualification.json'
MAX_AGE_MS = 120000  # utility schedule validity; never the native command lease
FIELDS = {'kind', 'scenarioSHA256', 'candidateSHA256', 'plantBindingSHA256',
          'stateSHA256', 'journalSHA256', 'step', 'issuedAtMs', 'commandId',
          'storagePowerKw', 'utilityPccTargetKw'}


def statement(binding, state, journal, step, issued_at):
    scenario, sha = load_scenario()
    if type(step) is not int or not 0 <= step < 5:
        raise ValueError('Explicit utility step required')
    row = scenario['schedule'][step]
    return {'kind': 'SIGNED_TEST_ONLY_AC01_UTILITY_REQUEST', 'scenarioSHA256': sha,
            'candidateSHA256': hashlib.sha256((ROOT/CANDIDATE).read_bytes()).hexdigest(),
            'plantBindingSHA256': binding, 'stateSHA256': state, 'journalSHA256': journal,
            'step': step, 'issuedAtMs': issued_at, 'commandId': row['id'],
            'storagePowerKw': row['storagePowerKw'], 'utilityPccTargetKw': row['utilityPccTargetKw']}


class UtilityRequestSource:
    def __init__(self, directory, certificate_pin, binding):
        import re
        if any(not isinstance(x, str) or not re.fullmatch('[0-9a-f]{64}', x)
               for x in (certificate_pin, binding)):
            raise ValueError('Explicit utility signer and plant pins required')
        self.config = {'signerSHA256': certificate_pin, 'plantBindingSHA256': binding,
                       'scenarioSHA256': load_scenario()[1],
                       'candidateSHA256': hashlib.sha256((ROOT/CANDIDATE).read_bytes()).hexdigest()}
        self.path = private_path(directory)
        self.inspect()

    @classmethod
    def create(cls, directory, certificate_pin, binding):
        path = private_path(directory, create=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        # Constructor validates the durable configuration on every later open.
        config = {'signerSHA256': certificate_pin, 'plantBindingSHA256': binding,
                  'scenarioSHA256': load_scenario()[1],
                  'candidateSHA256': hashlib.sha256((ROOT/CANDIDATE).read_bytes()).hexdigest()}
        with closing(sqlite3.connect(path)) as c:
            DurableStorageStore._configure(c)
            c.execute('CREATE TABLE utility (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL, next_step INTEGER NOT NULL, last_evaluated INTEGER NOT NULL, last_receipt TEXT)')
            c.execute('INSERT INTO utility VALUES (1,?,0,-1,NULL)', (encoded(config).decode(),))
            c.commit()
        return cls(directory, certificate_pin, binding)

    def _connect(self):
        if not private_path(self.path.parent).is_file():
            raise ValueError('Utility source missing; no reseed')
        c = sqlite3.connect(self.path.as_uri()+'?mode=rw', uri=True, timeout=0, isolation_level=None)
        DurableStorageStore._configure(c)
        return c

    def _load(self, c):
        rows = c.execute('SELECT config,next_step,last_evaluated,last_receipt FROM utility WHERE id=1').fetchall()
        if len(rows) != 1 or rows[0][0] != encoded(self.config).decode():
            raise ValueError('Utility source scope changed')
        if (self.config['scenarioSHA256'] != load_scenario()[1] or
                self.config['candidateSHA256'] != hashlib.sha256((ROOT/CANDIDATE).read_bytes()).hexdigest()):
            raise ValueError('Utility source pinned inputs changed')
        _, step, evaluated, receipt = rows[0]
        if type(step) is not int or not 0 <= step <= 5 or type(evaluated) is not int or evaluated < -1:
            raise ValueError('Utility replay state invalid')
        return step, evaluated, receipt

    def inspect(self):
        with closing(self._connect()) as c:
            step, evaluated, receipt = self._load(c)
        return {'nextStep': step, 'lastEvaluationMs': evaluated,
                'lastReceipt': json.loads(receipt) if receipt else None}

    def consume(self, evidence, certificate, state, journal, step, now):
        if type(now) is not int or not 0 <= now <= 2**53-1:
            raise ValueError('Explicit utility evaluation time required')
        raw = encoded(evidence)
        if len(raw) > 16384 or not isinstance(evidence, dict) or set(evidence) != {'statement', 'signature'}:
            raise ValueError('Bounded utility signature envelope required')
        evidence = json.loads(raw)  # freeze caller data before signature I/O
        s = evidence['statement']
        if (not isinstance(s, dict) or set(s) != FIELDS or type(s['issuedAtMs']) is not int
                or not 0 <= s['issuedAtMs'] <= 2**53-1):
            raise ValueError('Utility request schema differs')
        if type(s['step']) is not int or s != statement(self.config['plantBindingSHA256'], state, journal, step, s['issuedAtMs']):
            raise ValueError('Utility request state/scenario/candidate/command differs')
        if not 0 <= now-s['issuedAtMs'] <= MAX_AGE_MS:
            raise ValueError('Utility request is stale or future')
        if not isinstance(certificate, str) or len(certificate) > 8192 or certificate.count('-----BEGIN CERTIFICATE-----') != 1:
            raise ValueError('One bounded utility signer certificate required')
        try:
            pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest()
            signature = base64.b64decode(evidence['signature'], validate=True)
        except (TypeError, ValueError) as error:
            raise ValueError('Malformed utility signer/signature') from error
        if pin != self.config['signerSHA256'] or not 1 <= len(signature) <= 512:
            raise ValueError('Utility signer pin differs')
        with closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            next_step, last_evaluated, _ = self._load(c)
            if step != next_step or now < last_evaluated:
                raise ValueError('Utility replay, order or clock regression refused')
            with tempfile.TemporaryDirectory(prefix='TEST_ONLY_utility_verify_') as tmp:
                p = Path(tmp); (p/'cert').write_text(certificate)
                command(['verify', '-trusted', str(p/'cert'), '-partial_chain', str(p/'cert')])
                (p/'public').write_bytes(command(['x509', '-in', str(p/'cert'), '-pubkey', '-noout']))
                (p/'body').write_bytes(encoded(s)); (p/'signature').write_bytes(signature)
                command(['dgst', '-sha384', '-verify', str(p/'public'), '-signature', str(p/'signature'), str(p/'body')])
            receipt = {'kind': 'CONSUMED_TEST_ONLY_UTILITY_REQUEST', 'step': step,
                       'requestSHA256': hashlib.sha256(raw).hexdigest(),
                       'signerSHA256': pin, 'statement': s, 'operationallyAuthorized': False}
            c.execute('UPDATE utility SET next_step=?,last_evaluated=?,last_receipt=? WHERE id=1',
                      (step+1, now, encoded(receipt).decode()))
            c.commit()
        return receipt
