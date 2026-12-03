from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from durable_storage import DurableStorageStore
from independent_protection import IndependentProtection
from protected_storage_adapter import ProtectedStorageAdapter
from test_independent_protection import sample


class ProtectedPlantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.plant = DurableStorageStore.create(Path(self.temp.name)/'plant', 'synthetic.protected.plant.1')
        state = self.plant.state_token()['expectedStateSHA256']
        self.sample = sample(stateSHA256=state)
        self.command = {'id': 'protected', 'storagePowerKw': '2', 'expectedStateSHA256': state}
        self.relay = IndependentProtection()
        self.adapter = ProtectedStorageAdapter(self.plant, self.relay, lambda: dict(self.sample), lambda: 0)

    def test_healthy_step_matches_separate_relay_prediction(self):
        result = self.adapter.execute(self.command, lambda: True)
        self.assertTrue(result['receipt']['applied'])
        self.assertEqual(result['after']['storedEnergyKWh'], '4.375000')
        self.assertEqual(len(self.adapter.protection_results), 2)
        self.assertEqual(self.adapter.protection_results[-1]['predicted']['nextStoredEnergyKWh'], '4.375')

    def test_unsafe_request_never_reaches_step_evaluation(self):
        import durable_storage
        actual = durable_storage.evaluate
        operations = []
        def observed(*args, **kwargs):
            operations.append(args[1])
            return actual(*args, **kwargs)
        before = self.plant.export()
        authorize = Mock(return_value=True)
        with patch.object(durable_storage, 'evaluate', side_effect=observed), self.assertRaises(ValueError):
            self.adapter.execute({**self.command, 'storagePowerKw': '9'}, authorize)
        self.assertNotIn('STEP', operations)
        authorize.assert_not_called()
        self.assertEqual(self.plant.export(), before)

    def test_fault_during_evaluation_rolls_back_and_latches_trip(self):
        calls = []
        def sensors():
            calls.append(1)
            return {**self.sample, 'frequencyHz': '60' if len(calls) == 1 else '61'}
        self.adapter = ProtectedStorageAdapter(self.plant, self.relay, sensors, lambda: 0)
        before = self.plant.export()
        with self.assertRaises(ValueError):
            self.adapter.execute(self.command, lambda: True)
        self.assertEqual(self.plant.export(), before)
        self.assertEqual(self.adapter.protection_results[-1]['state'], 'TRIPPED')
        self.assertEqual(self.relay.evaluate(self.sample, self.command, 1)['state'], 'TRIPPED')

    def test_protection_remains_available_without_controller(self):
        self.sample.update(controllerAvailable=False, communicationsAvailable=False, voltageV='260')
        authorize = Mock(side_effect=AssertionError('Controller should not be called'))
        before = self.plant.export()
        with self.assertRaises(ValueError):
            self.adapter.execute(self.command, authorize)
        self.assertEqual(self.plant.export(), before)
        self.assertTrue(self.adapter.protection_results[-1]['localTripDemand'])
        authorize.assert_not_called()
