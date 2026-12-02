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
from writer_authority import WriterAuthority
from authority_bootstrap import ScopedIngressAuthority

PINS = ['candidate-machines/ENI_EXT_ObservationQualification.json', 'tools/observation_validity_gate.hpp',
        'tools/authority_bootstrap.py', 'tools/writer_authority.py', 'tools/native_observation_core.cpp', 'tools/native_observation_core.py', 'tools/native_observation_fanout.py', 'tools/tls_native_worker.py', 'tools/voter_bridge/Worker.scala', 'tools/voter_bridge/worker.lisp', 'tools/voter_gate/ObservationGate.scala', 'tools/voter_gate/gate.lisp', 'tools/authenticated_observation_ingress.py']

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
    authority: WriterAuthority
    enrollment_id: str
    _state: _GrantState = field(default_factory=_GrantState, compare=False, repr=False)

    @classmethod
    def issue_test_only(cls, inbox, authority, lease_ms=250, lifetime_ms=60000):
        if not isinstance(authority,(WriterAuthority,ScopedIngressAuthority)):raise ValueError('Durable writer authority required')
        if not isinstance(inbox, ObservationInbox) or not inbox.config['simulatorEpoch']:
            raise ValueError('Signed-simulator inbox required')
        if type(lease_ms) is not int or not 1 <= lease_ms <= 1000 or lease_ms > inbox.config['maxAgeMs']:
            raise ValueError('Invalid local lease bound')
        if type(lifetime_ms) is not int or not 1 <= lifetime_ms <= 60000:
            raise ValueError('Invalid local grant lifetime')
        state = inbox.inspect()
        scope=cls.scope_for(inbox)
        enrollment=authority.authorize_scope(scope)
        return cls(state['inboxId'], inbox.config_digest, inbox.config['serverCertificateSHA256'],
                   inbox.config['simulatorEpoch'], source_pins(), lease_ms, time.monotonic()+lifetime_ms/1000, authority, enrollment)

    @staticmethod
    def scope_for(inbox):
        return {'inboxId':inbox.inspect()['inboxId'],'configurationSHA256':inbox.config_digest,
                'certificateSHA256':inbox.config['serverCertificateSHA256'],'epoch':inbox.config['simulatorEpoch'],
                'sourcePins':dict(source_pins())}

    def scope(self):
        return {'inboxId':self.inbox_id,'configurationSHA256':self.configuration_sha256,
                'certificateSHA256':self.certificate_sha256,'epoch':self.epoch,'sourcePins':dict(self.pins)}

    def durable_active(self):
        return self.authority.is_active(self.enrollment_id,self.scope())

    def revision(self):
        # Stable scope hash; expiry stays process-local and cannot become a restored lease.
        return digest({'inbox': self.inbox_id, 'configuration': self.configuration_sha256,
                       'certificate': self.certificate_sha256, 'epoch': self.epoch,
                       'pins': self.pins, 'leaseMs': self.lease_ms, 'authority':self.authority.authority_id,'enrollment':self.enrollment_id})

class AuthenticatedObservationIngress:
    def __init__(self, inbox, grant, core):
        self._inbox, self._grant, self._core = inbox, grant, core
        self._lock = threading.RLock()
        self._revoked = False
        self._validate()
        if core.epoch != grant.epoch or core.revision != grant.revision() or core.lease_ms != grant.lease_ms:
            raise ValueError('Native owner/grant scope mismatch')
        try:
            if any(row['status']=='PENDING' for row in inbox.native_deliveries()):
                raise ValueError('Unresolved native delivery requires fresh scope requalification')
        except BaseException:
            self.revoke('INGRESS_FAILURE')
            raise
        owner = weakref.ref(self)
        core.bind_owner(lambda: owner() is not None and owner()._valid_at_use())

    def _valid_at_use(self):
        def local_valid():
            return not self._revoked and not self._grant._state.revoked and time.monotonic() < self._grant.expires_monotonic
        return local_valid() and source_pins()==self._grant.pins and self._grant.durable_active() and source_pins()==self._grant.pins and local_valid()

    def _validate(self):
        g, s = self._grant, self._inbox.inspect()
        if (self._revoked or g._state.revoked or not g.durable_active() or time.monotonic() >= g.expires_monotonic or source_pins() != g.pins or
            s['inboxId'] != g.inbox_id or s['configurationSHA256'] != g.configuration_sha256 or
            self._inbox.config['serverCertificateSHA256'] != g.certificate_sha256 or
            self._inbox.config['simulatorEpoch'] != g.epoch):
            raise ValueError('Writer grant expired, revoked or scope changed')

    def revoke(self,reason="OWNER_REVOKED"):
        with self._lock:
            self._revoked = True
            self._grant._state.revoked = True
            try:self._grant.authority.revoke(self._grant.enrollment_id,reason)
            finally:self._core.revoke()

    def deliver(self, sequence, evidence, certificate):
        with self._lock:
            reserved = False
            try:
                self._validate()
                body = encode(evidence)
                if len(body) > 16384:raise ValueError('Evidence exceeds ingress bound')
                evidence = json.loads(body)
                # The stored receipt and signature, not caller flags, determine the frame.
                self._inbox.begin_native_delivery(sequence,self._grant.revision())
                reserved = True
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
                if not result['ingested'] or result['reason'] in {'OWNER_OR_SAMPLE_INVALID_AT_USE','NATIVE_EXCEPTION_DENIED'}:
                    raise ValueError('Native core refused verified ingress')
                self._inbox.acknowledge_native_delivery(sequence,self._grant.revision())
                return {'sequence': sequence, 'receiptSHA256': accepted['receiptSHA256'],
                        'grantRevision': self._grant.revision(), 'signatureVerified': True,
                        'nativeResult': result, 'physicalTruthVerified': False,
                        'acceptedDomainSourceActivationPerformed': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0}
            except BaseException:
                try:
                    if reserved:self._inbox.cancel_unconsumed_delivery(sequence,self._grant.revision())
                finally:self.revoke("INGRESS_FAILURE")
                raise
