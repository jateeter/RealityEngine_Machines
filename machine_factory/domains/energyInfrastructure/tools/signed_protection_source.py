"""Pinned detached TEST_ONLY sensor statements with durable replay exclusion."""
import base64
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import ssl
import tempfile
from durable_storage import private_path, DurableStorageStore
from independent_protection import SAMPLE_FIELDS, decimal
from simulator_evidence import encoded, command

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'schemaVersion', 'kind', 'plantBindingSHA256', 'epoch', 'sequence',
          'profileSHA256', 'calibrationRevision', 'clockUncertaintyMs', 'sample'}


def contract():
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
            ['assets/generic-protection-profile.json', 'tools/signed_protection_source.py', 'tools/independent_protection.py']}


def configuration(pin, binding, epoch):
    if (not isinstance(pin, str) or not re.fullmatch('[0-9a-f]{64}', pin)
            or not isinstance(binding, str) or not re.fullmatch('[0-9a-f]{64}', binding)
            or not isinstance(epoch, str) or not re.fullmatch('[A-Za-z0-9_.-]{1,80}', epoch)):
        raise ValueError('Explicit sensor signer, plant and epoch required')
    return {'kind': 'TEST_ONLY_PINNED_PROTECTION_SOURCE', 'certificateSHA256': pin,
            'plantBindingSHA256': binding, 'epoch': epoch, 'sourcePins': contract(),
            'maxAgeMs': 2000, 'calibrationRevision': 'GENERIC_SIMULATED_CALIBRATION_V1'}


class SignedProtectionSource:
    def __init__(self, directory, pin, binding, epoch):
        self.config = configuration(pin, binding, epoch)
        self._signer_material = None
        self.path = private_path(directory)
        if not self.path.is_file():
            raise ValueError('Sensor source missing; no automatic reseed')
        self.inspect()

    @classmethod
    def create(cls, directory, pin, binding, epoch):
        config = configuration(pin, binding, epoch)
        path = private_path(directory, create=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path, timeout=0, isolation_level=None)) as c:
            DurableStorageStore._configure(c)
            c.execute('BEGIN IMMEDIATE')
            c.execute('CREATE TABLE sensor (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL, sequence INTEGER NOT NULL, observed INTEGER NOT NULL, evaluated INTEGER NOT NULL)')
            c.execute('INSERT INTO sensor VALUES(1,?,0,-1,-1)', (encoded(config).decode(),))
            c.commit()
        return cls(directory, pin, binding, epoch)

    def _connect(self):
        path = private_path(self.path.parent)
        if not path.is_file(): raise ValueError('Sensor source missing; no reseed')
        c = sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, timeout=0, isolation_level=None)
        try: DurableStorageStore._configure(c)
        except BaseException:
            c.close()
            raise
        return c

    def _load(self, c):
        rows = c.execute('SELECT id,config,sequence,observed,evaluated FROM sensor').fetchall()
        if (len(rows) != 1 or rows[0][0] != 1 or rows[0][1] != encoded(self.config).decode()
                or self.config['sourcePins'] != contract()):
            raise ValueError('Sensor source configuration/source mismatch')
        seq, observed, evaluated = rows[0][2:]
        if (any(type(v) is not int for v in [seq, observed, evaluated]) or not 0 <= seq <= 2**53-1
                or (seq == 0 and (observed != -1 or evaluated != -1))
                or (seq > 0 and not 0 <= observed <= evaluated <= 2**53-1)):
            raise ValueError('Sensor source replay state invalid')
        return seq, observed, evaluated

    def inspect(self):
        with closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            seq, observed, evaluated = self._load(c)
            c.commit()
            return {'sequence': seq, 'lastObservedAtMs': observed, 'lastEvaluationMs': evaluated}

    def _public_key(self, certificate):
        """Parse immutable pinned key material once; never cache a signature verdict.

        Certificate validity and the detached signature are checked on every read.
        No temporary file path or caller-owned mutable object is retained.
        """
        if (not isinstance(certificate, str) or len(certificate) > 8192
                or certificate.count('-----BEGIN CERTIFICATE-----') != 1
                or hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest() != self.config['certificateSHA256']):
            raise ValueError('Sensor signer pin mismatch')
        if self._signer_material is not None:
            previous, public = self._signer_material
            if certificate == previous:
                return public
        with tempfile.TemporaryDirectory(prefix='TEST_ONLY_sensor_key_') as td:
            root = Path(td); (root/'cert').write_text(certificate)
            public = command(['x509', '-in', str(root/'cert'), '-pubkey', '-noout'])
            (root/'pub').write_bytes(public)
            if b'ASN1 OID: secp384r1' not in command(['pkey', '-pubin', '-in', str(root/'pub'), '-text_pub', '-noout']):
                raise ValueError('Sensor signer must use P-384')
        self._signer_material = (certificate, public)
        return public

    def accept(self, evidence, certificate, evaluation_ms):
        if (not isinstance(evidence, dict) or set(evidence) != {'statement', 'signature'}
                or type(evaluation_ms) is not int or not 0 <= evaluation_ms <= 2**53-1):
            raise ValueError('Invalid bounded sensor evidence')
        # Freeze untrusted mutable input before any signature I/O or validation.
        body = encoded(evidence)
        if len(body) > 16384:
            raise ValueError('Sensor evidence exceeds bound')
        evidence = json.loads(body)
        s = evidence['statement']
        if (not isinstance(s, dict) or set(s) != FIELDS or s['schemaVersion'] != '1.0.0'
                or s['kind'] != 'SIGNED_TEST_ONLY_PROTECTION_SAMPLE'
                or s['plantBindingSHA256'] != self.config['plantBindingSHA256']
                or s['epoch'] != self.config['epoch']
                or s['profileSHA256'] != self.config['sourcePins']['assets/generic-protection-profile.json']
                or s['calibrationRevision'] != self.config['calibrationRevision']
                or type(s['sequence']) is not int or not 1 <= s['sequence'] <= 2**53-1
                or type(s['clockUncertaintyMs']) is not int or not 0 <= s['clockUncertaintyMs'] <= 100):
            raise ValueError('Sensor statement scope invalid')
        sample = s['sample']
        if (not isinstance(sample, dict) or set(sample) != SAMPLE_FIELDS
                or type(sample['observedAtMs']) is not int or not 0 <= sample['observedAtMs'] <= 2**53-1
                or sample['quality'] not in ['GOOD', 'UNKNOWN']
                or type(sample['controllerAvailable']) is not bool or type(sample['communicationsAvailable']) is not bool
                or not isinstance(sample['stateSHA256'], str) or not re.fullmatch('[0-9a-f]{64}', sample['stateSHA256'])):
            raise ValueError('Signed sensor sample schema invalid')
        for field in ['voltageV', 'frequencyHz', 'storedEnergyKWh', 'storagePowerKw', 'pccImportKw']:
            if sample[field] is not None or sample['quality'] == 'GOOD': decimal(sample[field])
        if (not isinstance(certificate, str) or len(certificate) > 8192 or certificate.count('-----BEGIN CERTIFICATE-----') != 1):
            raise ValueError('Expected one pinned sensor certificate')
        try:
            pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest()
            signature = base64.b64decode(evidence['signature'], validate=True)
        except (ValueError, TypeError) as error:
            raise ValueError('Malformed sensor certificate/signature') from error
        if pin != self.config['certificateSHA256'] or not 1 <= len(signature) <= 512:
            raise ValueError('Sensor signer pin mismatch')
        with closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            seq, last_observed, last_evaluated = self._load(c)
            observed = sample['observedAtMs']
            if (s['sequence'] != seq+1 or observed < last_observed or evaluation_ms < last_evaluated
                    or not 0 <= evaluation_ms-observed or evaluation_ms-observed+s['clockUncertaintyMs'] > self.config['maxAgeMs']):
                raise ValueError('Sensor replay, clock regression or stale evidence')
            with tempfile.TemporaryDirectory(prefix='TEST_ONLY_sensor_verify_') as td:
                root = Path(td)
                (root/'cert').write_text(certificate)
                command(['verify', '-trusted', str(root/'cert'), '-partial_chain', str(root/'cert')])
                (root/'pub').write_bytes(self._public_key(certificate))
                (root/'body').write_bytes(encoded(s)); (root/'sig').write_bytes(signature)
                command(['dgst', '-sha384', '-verify', str(root/'pub'), '-signature', str(root/'sig'), str(root/'body')])
            self._load(c)  # Source/profile/configuration must still match after crypto I/O.
            c.execute('UPDATE sensor SET sequence=?,observed=?,evaluated=? WHERE id=1', (s['sequence'], observed, evaluation_ms))
            c.commit()
        return json.loads(encoded(sample))

    def provider(self, evidence_supplier, certificate, evaluation_clock):
        if not callable(evidence_supplier) or not callable(evaluation_clock):
            raise ValueError('Trusted evidence supplier and evaluation clock required')
        self._public_key(certificate)  # Parse before issuing any one-second command.
        return lambda: self.accept(evidence_supplier(), certificate, evaluation_clock())
