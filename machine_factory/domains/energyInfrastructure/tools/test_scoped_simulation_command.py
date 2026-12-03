"""Unit spies test the boundary; live C++ probe is separate."""
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch
import scoped_simulation_command as command

class CommandTests(unittest.TestCase):
    def setUp(self):
        self.grant = SimpleNamespace(epoch='epoch', lease_ms=1000, expires_monotonic=time.monotonic()+30,
            _state=SimpleNamespace(revoked=False), pins=command.source_pins(), durable_active=lambda: True, revision=lambda: 'revision')
        self.result = {'ingested': False, 'simulationInvoked': True, 'reason': 'SIMULATION_CALLBACK',
            'simulationCallbacks': 1, 'nativePeCoreSourceRegistered': True,
            'acceptedDomainSourceActivationPerformed': False, 'controlAction': 'DENY', 'behavioralCasesRun': 0}
        self.core = SimpleNamespace(epoch='epoch', revision='revision', lease_ms=1000, attempt_simulation=lambda: self.result)
        self.gate = command.ScopedSimulationCommand(self.core, self.grant, 'a'*64)

    def denied(self, cap=None):
        with patch.object(command, 'adapter') as adapter, self.assertRaises(ValueError):
            self.gate.execute(cap or self.gate.capability())
        adapter.assert_not_called()
        self.assertEqual(self.gate.adapter_calls, 0)

    def test_altered_token_asset_command_and_extra_field(self):
        for key in ['token', 'assetId', 'command', 'verified']:
            self.setUp()
            cap = self.gate.capability(); cap[key] = 'forged'
            self.denied(cap)

    def test_owner_revocation(self):
        self.grant._state.revoked = True
        self.denied()

    def test_expiry(self):
        self.gate._deadline = time.monotonic()-1
        self.denied()

    def test_native_hold_and_malformed_result(self):
        for value in [False, 1]:
            self.setUp(); self.result['simulationInvoked'] = value
            self.denied()

    def test_source_drift(self):
        with patch.object(command, 'pins', return_value={}):
            self.denied()

    def test_owner_lost_during_native_check(self):
        def invalidate():
            self.grant._state.revoked = True
            return self.result
        self.core.attempt_simulation = invalidate
        self.denied()

    def test_adapter_error_consumes_capability_without_retry(self):
        with patch.object(command, 'adapter', side_effect=ValueError('Unknown completion')) as adapter:
            with self.assertRaises(ValueError):
                self.gate.execute(self.gate.capability())
            with self.assertRaises(ValueError):
                self.gate.execute(self.gate.capability())
        self.assertEqual(adapter.call_count, 1)

    def test_invalid_lifetimes(self):
        for lifetime in [True, 0, 1001]:
            with self.assertRaises(ValueError):
                command.ScopedSimulationCommand(self.core, self.grant, 'a'*64, lifetime)

    def durable_gate(self):
        import tempfile
        from pathlib import Path
        from command_intent_store import CommandIntentStore
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.grant.revision = lambda: 'a'*64
        self.core.revision = 'a'*64
        self.store = CommandIntentStore.create(Path(temp.name)/'intent', self.grant.revision())
        self.gate = command.ScopedSimulationCommand(self.core, self.grant, 'b'*64, intent_store=self.store)

    def test_durable_reservation_precedes_adapter_and_blocks_reconstructed_retry(self):
        self.durable_gate()
        def failed_adapter(*args):
            self.assertEqual(self.store.inspect()['state'], 'PENDING')
            raise ValueError('Uncertain completion')
        with patch.object(command, 'adapter', side_effect=failed_adapter) as adapter:
            with self.assertRaises(ValueError):
                self.gate.execute(self.gate.capability())
            reconstructed = command.ScopedSimulationCommand(self.core, self.grant, 'b'*64, intent_store=self.store)
            with self.assertRaises(ValueError):
                reconstructed.execute(reconstructed.capability())
            self.assertEqual(adapter.call_count, 1)
            self.assertEqual(reconstructed.adapter_calls, 0)
        self.assertEqual(self.store.inspect()['state'], 'PENDING')

    def test_durable_store_failure_prevents_native_and_adapter(self):
        self.durable_gate()
        with patch.object(self.store, 'reserve', side_effect=OSError('Disk unavailable')):
            with patch.object(command, 'adapter') as adapter, self.assertRaises(OSError):
                self.gate.execute(self.gate.capability())
            adapter.assert_not_called()
        self.assertEqual(self.gate.adapter_calls, 0)

class InitializedCommandProfileTests(unittest.TestCase):
    setUp = CommandTests.setUp
    def test_unknown_profile_and_missing_durable_plant_refused(self):
        for profile in ['arbitrary', {'storagePowerKw':'9'}, 'INITIALIZED_RAMP_CHARGE']:
            with self.assertRaises((ValueError, TypeError)):
                command.ScopedSimulationCommand(self.core, self.grant, 'a'*64, command_profile=profile)

    def test_generic_plant_cannot_select_initialized_ramp(self):
        import tempfile
        from pathlib import Path
        from durable_storage import DurableStorageStore
        from command_intent_store import CommandIntentStore
        from fenced_storage_adapter import FencedStorageAdapter
        with tempfile.TemporaryDirectory() as td:
            plant=DurableStorageStore.create(Path(td)/'plant','profile.refusal')
            self.grant.revision=lambda:'a'*64;self.core.revision='a'*64
            intent=CommandIntentStore.create(Path(td)/'intent',self.grant.revision())
            before=plant.export()
            with self.assertRaises(ValueError):
                command.prepare_initialized_ramp(FencedStorageAdapter(plant),plant.state_token()['expectedStateSHA256'])
            self.assertEqual(plant.export(),before)

    def test_prepared_profile_binds_plant_state_and_fixed_action(self):
        import tempfile
        import hashlib
        from pathlib import Path
        from durable_storage import DurableStorageStore
        from command_intent_store import CommandIntentStore
        from fenced_storage_adapter import FencedStorageAdapter
        raw=(command.ROOT/'assets/storage-device-opening-profile.json').read_bytes()
        selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(raw).hexdigest()}
        with tempfile.TemporaryDirectory() as td:
            plant=DurableStorageStore.create(Path(td)/'plant','prepared.ramp',selector)
            adapter=FencedStorageAdapter(plant);state=plant.state_token()['expectedStateSHA256']
            prepared=command.prepare_initialized_ramp(adapter,state)
            self.grant.revision=lambda:'a'*64;self.core.revision='a'*64
            intent=CommandIntentStore.create(Path(td)/'intent',self.grant.revision())
            gate=command.ScopedSimulationCommand(self.core,self.grant,state,intent_store=intent,persistent_adapter=adapter,command_profile=prepared)
            self.assertEqual(gate.capability()['command']['storagePowerKw'],'-1')
            with self.assertRaises(ValueError):
                command.ScopedSimulationCommand(self.core,self.grant,'b'*64,intent_store=intent,persistent_adapter=adapter,command_profile=prepared)
            cap=gate.capability();cap['command']['storagePowerKw']='2'
            with self.assertRaises(ValueError):gate.execute(cap)
            self.assertEqual(gate.adapter_calls,0)
            self.assertIsNone(intent.inspect())
