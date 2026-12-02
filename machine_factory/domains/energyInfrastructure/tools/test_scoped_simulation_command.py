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
