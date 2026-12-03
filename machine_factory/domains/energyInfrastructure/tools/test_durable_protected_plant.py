from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from durable_storage import DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from protected_storage_adapter import ProtectedStorageAdapter
from test_independent_protection import sample


class DurableProtectedPlantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plant = DurableStorageStore.create(self.root/'plant', 'synthetic.durable.protected.1')
        self.binding = plant_binding(self.plant)
        self.relay = DurableProtection.create(self.root/'relay', self.binding)
        token = self.plant.state_token()['expectedStateSHA256']
        self.sample = sample(stateSHA256=token)
        self.command = {'id': 'durable-protected', 'storagePowerKw': '2', 'expectedStateSHA256': token}

    def test_trip_before_commit_persists_open_and_restart_blocks_dispatch(self):
        calls = []
        def sensors():
            calls.append(1)
            return {**self.sample, **({'frequencyHz': '61', 'controllerAvailable': False, 'communicationsAvailable': False} if len(calls) == 2 else {})}
        adapter = ProtectedStorageAdapter(self.plant, self.relay, sensors, lambda: 0)
        before = self.plant.export()
        authorize = Mock(return_value=True)
        with self.assertRaises(ValueError): adapter.execute(self.command, authorize)
        self.assertEqual(authorize.call_count, 1)
        self.assertEqual(self.plant.export(), before)
        restarted = DurableProtection(self.root/'relay', self.binding)
        self.assertEqual(restarted.snapshot()['position'], 'OPEN')
        adapter = ProtectedStorageAdapter(self.plant, restarted, lambda: self.sample, lambda: 1)
        authorize = Mock(return_value=True)
        with self.assertRaises(ValueError): adapter.execute(self.command, authorize)
        authorize.assert_not_called()
        self.assertEqual(self.plant.export(), before)
        self.assertEqual(restarted.snapshot()['position'], 'OPEN')

    def test_healthy_durable_interlock_allows_component_step(self):
        adapter = ProtectedStorageAdapter(self.plant, self.relay, lambda: self.sample, lambda: 0)
        result = adapter.execute(self.command, lambda: True)
        self.assertTrue(result['receipt']['applied'])
        self.assertEqual(result['after']['storedEnergyKWh'], '4.375000')
        self.assertEqual(DurableProtection(self.root/'relay', self.binding).snapshot()['position'], 'CLOSED')

    def test_other_plant_binding_is_rejected(self):
        other = DurableStorageStore.create(self.root/'other-plant', 'synthetic.other.protected.1')
        with self.assertRaises(ValueError): ProtectedStorageAdapter(other, self.relay, lambda: self.sample, lambda: 0)
