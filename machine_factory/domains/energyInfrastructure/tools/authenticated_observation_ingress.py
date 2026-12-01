"""TEST_ONLY authenticated inbox -> owner grant -> in-process native simulation.

No external endpoint accepts caller-supplied frames or verified/authenticated flags.
The owner is trusted Python code; this is not a sandbox against code in that process.
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import threading
import time
import weakref
from observation_inbox import ObservationInbox, ROOT, digest, encode, milliseconds, now

PINS = ['candidate-machines/ENI_EXT_ObservationQualification.json', 'tools/observation_validity_gate.hpp',
        'tools/native_observation_core.cpp', 'tools/native_observation_core.py', 'tools/authenticated_observation_ingress.py']

def source_pins():
    return tuple((p, hashlib.sha256((ROOT / p).read_bytes()).hexdigest()) for p in PINS)

@dataclass
class _GrantState:
    revoked: bool = False

@dataclass(frozen=True)
class WriterGrant:
    inbox_id: str
    configuration_sha256: str
    certificate_sha256: str
    epoch: str
    pins: tuple
    lease_ms: int
    expires_monotonic: float
    _state: _GrantState = field(default_factory=_GrantState, compare=False, repr=False)

    @classmethod
    def issue_test_only(cls, inbox, lease_ms=250, lifetime_ms=60000):
        if not isinstance(inbox, ObservationInbox) or not inbox.config['simulatorEpoch']:
            raise ValueError('Signed-simulator inbox required')
        if type(lease_ms) is not int or not 1 <= lease_ms <= 1000 or lease_ms > inbox.config['maxAgeMs']:
            raise ValueError('Invalid local lease bound')
        if type(lifetime_ms) is not int or not 1 <= lifetime_ms <= 60000:
            raise ValueError('Invalid local grant lifetime')
        state = inbox.inspect()
        return cls(state['inboxId'], inbox.config_digest, inbox.config['serverCertificateSHA256'],
                   inbox.config['simulatorEpoch'], source_pins(), lease_ms, time.monotonic()+lifetime_ms/1000)

    def revision(self):
        # Stable scope hash; expiry stays process-local and cannot become a restored lease.
        return digest({'inbox': self.inbox_id, 'configuration': self.configuration_sha256,
                       'certificate': self.certificate_sha256, 'epoch': self.epoch,
                       'pins': self.pins, 'leaseMs': self.lease_ms})

class AuthenticatedObservationIngress:
    def __init__(self, inbox, grant, core):
        self._inbox, self._grant, self._core = inbox, grant, core
        self._lock = threading.RLock()
        self._revoked = False
        self._validate()
        if core.epoch != grant.epoch or core.revision != grant.revision() or core.lease_ms != grant.lease_ms:
            raise ValueError('Native owner/grant scope mismatch')
        owner = weakref.ref(self)
        core.bind_owner(lambda: owner() is not None and owner()._valid_at_use())

    def _valid_at_use(self):
        return not self._revoked and not self._grant._state.revoked and time.monotonic() < self._grant.expires_monotonic

    def _validate(self):
        g, s = self._grant, self._inbox.inspect()
        if (self._revoked or g._state.revoked or time.monotonic() >= g.expires_monotonic or source_pins() != g.pins or
            s['inboxId'] != g.inbox_id or s['configurationSHA256'] != g.configuration_sha256 or
            self._inbox.config['serverCertificateSHA256'] != g.certificate_sha256 or
            self._inbox.config['simulatorEpoch'] != g.epoch):
            raise ValueError('Writer grant expired, revoked or scope changed')

    def revoke(self):
        with self._lock:
            self._revoked = True
            self._grant._state.revoked = True
            self._core.revoke()

    def deliver(self, sequence, evidence, certificate):
        with self._lock:
            try:
                self._validate()
                body = encode(evidence)
                if len(body) > 16384:raise ValueError('Evidence exceeds ingress bound')
                evidence = json.loads(body)
                # The stored receipt and signature, not caller flags, determine the frame.
                accepted = self._inbox.consume_simulated(sequence, evidence, certificate)
                self._validate()
                statement = evidence['statement']
                draft = accepted['nativeSourceDraft']
                vector = draft['vector']
                if (accepted['configurationSHA256'] != self._grant.configuration_sha256 or
                    not accepted['simulatorEvidenceVerified'] or len(vector) != 32 or
                    any(type(v) not in (int, float) or v not in (0, 1) for v in vector)):
                    raise ValueError('Verified receipt projection invalid')
                # Reserve enough sample freshness for the whole native lease, not just receipt verification.
                if milliseconds(now())-milliseconds(statement['observedAt'])+statement['clockUncertaintyMs']+self._grant.lease_ms > self._inbox.config['maxAgeMs']:
                    raise ValueError('Verified sample has insufficient remaining freshness')
                result = self._core.deliver(vector, milliseconds(statement['observedAt']),
                                            statement['clockUncertaintyMs'], self._inbox.config['maxAgeMs'])
                if not result['ingested']:
                    raise ValueError('Native core refused verified ingress')
                return {'sequence': sequence, 'receiptSHA256': accepted['receiptSHA256'],
                        'grantRevision': self._grant.revision(), 'signatureVerified': True,
                        'nativeResult': result, 'physicalTruthVerified': False,
                        'acceptedDomainSourceActivationPerformed': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0}
            except BaseException:
                self.revoke()
                raise
