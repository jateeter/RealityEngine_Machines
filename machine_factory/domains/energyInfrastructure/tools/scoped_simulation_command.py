"""Trusted-owner TEST_ONLY one-use capability; never an operating command API."""
from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import subprocess
import threading
import time
from native_boundary_timing import span
from authenticated_observation_ingress import PINS, source_pins
from native_observation_fanout import RequiredNativeFanout
from command_intent_store import CommandIntentStore
from fenced_storage_adapter import FencedStorageAdapter
from prepared_storage_adapter import PreparedProtectedStorageAdapter

ROOT = Path(__file__).resolve().parents[1]

def adapter(operation, command=None):
    request = {'operation': operation}
    if command is not None:
        request['command'] = command
    result = subprocess.run(['node', str(ROOT/'tools/scoped_simulation_adapter.mjs')],
                            input=json.dumps(request), capture_output=True, text=True, timeout=10, check=True)
    if len(result.stdout) > 65536:
        raise ValueError('Adapter result bound exceeded')
    return json.loads(result.stdout)

def pins():
    paths = sorted(set([*PINS, 'asset-manifest.json', 'tools/scoped_simulation_command.py',
             'tools/scoped_simulation_adapter.mjs', 'tools/simulate_storage_component.mjs',
             'tools/screen_storage_proposal.mjs', 'tools/assess_risk.mjs',
             'tools/evaluate_meter_interval.mjs', 'tools/decode_sunspec_power.mjs',
             *[e['path'] for e in json.loads((ROOT/'asset-manifest.json').read_text())['files']]]))
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}

@dataclass(frozen=True)
class _PreparedInitializedRamp:
    # Intent only: native validity and state binding are still checked at use.
    state_sha256: str
    plant_binding: str
    command_id: str = "scoped-ramp-charge"

    def command(self):
        return {'id':self.command_id,'storagePowerKw':'-1','expectedStateSHA256':self.state_sha256}


def prepare_initialized_ramp(persistent_adapter, expected_state):
    """Validate the opening before acquiring a short-lived native lease."""
    if not isinstance(persistent_adapter, FencedStorageAdapter):
        raise ValueError('Initialized ramp requires an explicit durable plant')
    observation = persistent_adapter.store.observe()
    if (observation.get('openingInitialization') is None
            or observation['stateRevision'] != 'sim.0'
            or observation['storedEnergyKWh'] != '3.600000'
            or observation['power']['rawValue'] != 6000
            or persistent_adapter.store.state_token()['expectedStateSHA256'] != expected_state):
        raise ValueError('Initialized ramp requires the exact fresh opening state')
    return _PreparedInitializedRamp(expected_state, persistent_adapter.identity())


def prepare_recovery_ramp(persistent_adapter,expected_state):
    """New command on a proven rolled-back opening; never a restored capability."""
    opening=prepare_initialized_ramp(persistent_adapter,expected_state)
    return _PreparedInitializedRamp(opening.state_sha256,opening.plant_binding,'scoped-recovery-charge')


@dataclass(frozen=True)
class _PreparedCommittedContinuation(_PreparedInitializedRamp):
    journal_sha256: str = ''


def prepare_committed_continuation(persistent_adapter, expected_state, expected_journal_sha256, *, pending=False):
    """One bounded sim.1 -> sim.2 charge; never reopen an ambiguous command."""
    from durable_storage import encode
    if type(persistent_adapter) is not PreparedProtectedStorageAdapter or type(pending) is not bool:
        raise ValueError('Continuation requires an explicit prepared protected plant')
    store=persistent_adapter.store;journal=store.export();observation=store.observe()
    if (hashlib.sha256(encode(journal).encode()).hexdigest()!=expected_journal_sha256
            or journal['schemaVersion']!='1.1.0' or len(journal['events'])!=1
            or journal['events'][0]['operation']!='STEP'
            or journal['events'][0]['payload']['id'] not in {'scoped-ramp-charge','scoped-recovery-charge'}
            or journal['events'][0]['payload']['storagePowerKw']!='-1'
            or observation['stateRevision']!='sim.1' or observation['storedEnergyKWh']!='3.825000'
            or observation['power']['rawValue']!=3000
            or store.state_token()['expectedStateSHA256']!=expected_state):
        raise ValueError('Continuation requires the exact committed first charge')
    identity='scoped-restart-pending-charge' if pending else 'scoped-restart-continuation-charge'
    return _PreparedCommittedContinuation(expected_state,persistent_adapter.identity(),identity,expected_journal_sha256)


def prepare_refusal_recovery(persistent_adapter, expected_state, expected_journal_sha256):
    """New intent on a proven unchanged first charge; never reuse the refused ID."""
    prepared=prepare_committed_continuation(persistent_adapter,expected_state,expected_journal_sha256)
    return _PreparedCommittedContinuation(prepared.state_sha256,prepared.plant_binding,
        'scoped-restart-refusal-recovery-charge',prepared.journal_sha256)


def prepare_protection_recovery(persistent_adapter,expected_state,expected_journal_sha256,case,origin_case=None):
    """Explicit negative-fixture command, distinct from every quarantined intent."""
    from recovery_protection_faults import REFUSALS,recovery_identity
    command_id,_=recovery_identity(REFUSALS[0] if origin_case is None else origin_case,case)
    prepared=prepare_refusal_recovery(persistent_adapter,expected_state,expected_journal_sha256)
    return _PreparedCommittedContinuation(prepared.state_sha256,prepared.plant_binding,
        command_id,prepared.journal_sha256)


class ScopedSimulationCommand:
    """Private trusted process object; caller flags cannot grant native validity.

    One instance authorizes at most one adapter call against a fresh, fixed plant.
    Consumption precedes native evaluation and adapter entry. An uncertain result
    cannot be retried. An optional durable store fences reconstruction/replay;
    no restored capability, remote principal or physical access is provided.
    """
    def __init__(self, core, grant, expected_state, lifetime_ms=1000, intent_store=None, persistent_adapter=None, command_profile="LEGACY_DISCHARGE"):
        if type(lifetime_ms) is not int or not 1 <= lifetime_ms <= 1000:
            raise ValueError('Invalid command lifetime')
        if (core.epoch, core.revision, core.lease_ms) != (grant.epoch, grant.revision(), grant.lease_ms):
            raise ValueError('Command/native owner scope mismatch')
        if not isinstance(expected_state, str) or len(expected_state) != 64 or any(c not in '0123456789abcdef' for c in expected_state):
            raise ValueError('Invalid state digest')
        if intent_store is not None and (not isinstance(intent_store, CommandIntentStore) or intent_store.scope != grant.revision()):
            raise ValueError('Command intent/native scope mismatch')
        if persistent_adapter is not None and (not isinstance(persistent_adapter, FencedStorageAdapter) or intent_store is None):
            raise ValueError('Durable simulator dispatch requires explicit intent and adapter')
        from ac01_dispatch import _PreparedAC01Dispatch
        initialized_ramp = type(command_profile) in (_PreparedInitializedRamp,_PreparedCommittedContinuation,_PreparedAC01Dispatch)
        if initialized_ramp:
            if (persistent_adapter is None or command_profile.state_sha256 != expected_state
                    or command_profile.plant_binding != persistent_adapter.identity()):
                raise ValueError('Prepared ramp/plant/state scope mismatch')
        elif command_profile != 'LEGACY_DISCHARGE':
            raise ValueError('Unknown trusted simulation command profile')
        self._persistent_adapter = persistent_adapter
        self._intent_store = intent_store
        self._core, self._grant = core, grant
        # This exact adapter checks every sealed source byte twice inside the
        # protected plant transaction. Native owner/source and deadline checks
        # still run at every use; do not rescan the full package between them.
        self._prepared_source_fence = type(persistent_adapter) is PreparedProtectedStorageAdapter
        self._pins = None if self._prepared_source_fence else pins()
        self._deadline = time.monotonic() + lifetime_ms/1000
        self.boundary_timing=[]
        if self._prepared_source_fence:
            persistent_adapter.command_timing={'deadlineMonotonicNs':int(self._deadline*1000000000),
                'events':self.boundary_timing}
        self._command = command_profile.command() if initialized_ramp else {'id':'scoped-discharge','storagePowerKw':'2','expectedStateSHA256':expected_state}
        self._token = secrets.token_hex(32)
        self._lock = threading.Lock()
        self._used = False
        self.adapter_calls = 0

    def capability(self):
        return {'token': self._token, 'assetId': 'fixture.battery-inverter',
                'command': dict(self._command)}

    def _active(self):
        return (time.monotonic() < self._deadline and time.monotonic() < self._grant.expires_monotonic
                and not self._grant._state.revoked and source_pins() == self._grant.pins
                and self._grant.durable_active() and (self._prepared_source_fence or pins() == self._pins)
                and time.monotonic() < self._deadline and time.monotonic() < self._grant.expires_monotonic)

    def _intent_record(self):
        if self._persistent_adapter is None:
            return self._command
        return {'plantBindingSHA256': self._persistent_adapter.identity(), 'command': self._command}

    def _qualified(self):
        if not self._active():
            return False
        with span(self.boundary_timing,'protected-native-command'):
            result = RequiredNativeFanout.validate_for_core(self._core,self._core.attempt_simulation())
        return result['simulationInvoked'] and self._active()

    def execute(self, capability):
        with self._lock:
            if self._used:
                raise ValueError('Command capability already consumed')
            self._used = True
            if (not isinstance(capability, dict) or set(capability) != {'token', 'assetId', 'command'}
                    or not isinstance(capability['token'], str)
                    or not hmac.compare_digest(capability['token'], self._token)
                    or capability['assetId'] != 'fixture.battery-inverter'
                    or capability['command'] != self._command):
                raise ValueError('Command capability mismatch')
            if self._intent_store is not None:
                self._intent_store.reserve(self._intent_record())
            if not self._active():
                raise ValueError('Command owner expired, revoked or source changed')
            with span(self.boundary_timing,'initial-native-command'):
                result = RequiredNativeFanout.validate_for_core(self._core,self._core.attempt_simulation())
            if not result['simulationInvoked'] or not self._active():
                raise ValueError('Native qualification denied command')
            # Only the exact internal command enters the fixed test adapter.
            self.adapter_calls += 1
            response = (adapter('STEP', dict(self._command)) if self._persistent_adapter is None
                        else self._persistent_adapter.execute(dict(self._command), self._qualified))
            receipt = response['receipt']
            if (receipt['controlAction'] != 'DENY' or receipt['simulationOnly'] is not True
                    or receipt['behavioralCasesRun'] != 0 or not receipt['applied']
                    or receipt['replayed'] or receipt['observation'] != response['after']
                    or receipt['stateBinding']['matched'] is not True):
                raise ValueError('Simulation completion unknown or refused; no retry')
            if self._intent_store is not None:
                self._intent_store.acknowledge(self._intent_record(), response)
            return {'durableIntent': None if self._intent_store is None else self._intent_store.inspect(),
                    'kind': 'TEST_ONLY_SCOPED_SIMULATION_COMMAND', 'controlAction': 'DENY',
                    'behavioralCasesRun': 0, 'acceptanceStatus': 'NOT_RUN',
                    'adapterCalls': self.adapter_calls, 'nativeResult': result,
                    'commandSHA256': hashlib.sha256(json.dumps(self._command, sort_keys=True).encode()).hexdigest(),
                    'readback': response}
