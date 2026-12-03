from pathlib import Path
import tempfile
import unittest
from durable_storage import DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from protected_storage_adapter import ProtectedStorageAdapter
from signed_protection_source import SignedProtectionSource
from test_signed_protection_source import SensorKeyFixture


class SignedPlantTests(SensorKeyFixture, unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plant = DurableStorageStore.create(self.root/'plant', 'synthetic.signed.protected.1')
        self.binding = plant_binding(self.plant)
        self.relay = DurableProtection.create(self.root/'relay', self.binding)
        self.source = SignedProtectionSource.create(self.root/'sensor', self.pin, self.binding, 'signed.1')
        self.state = self.plant.state_token()['expectedStateSHA256']
        self.request = {'id': 'signed-protected', 'storagePowerKw': '2', 'expectedStateSHA256': self.state}

    def adapter(self, supplier):
        return ProtectedStorageAdapter(self.plant, self.relay, self.source.provider(supplier, self.certificate, lambda: 0), lambda: 0)

    def test_signed_fault_latches_and_rolls_back(self):
        seq = [0]
        def supplier():
            seq[0] += 1
            return self.evidence(self.source, sequence=seq[0], fields={'stateSHA256': self.state, 'frequencyHz': '61' if seq[0] == 2 else '60'})
        before = self.plant.export()
        with self.assertRaises(ValueError): self.adapter(supplier).execute(self.request, lambda: True)
        self.assertEqual(self.plant.export(), before)
        self.assertEqual(self.source.inspect()['sequence'], 2)
        self.assertEqual(DurableProtection(self.root/'relay', self.binding).snapshot()['position'], 'OPEN')

    def test_signature_failure_prevents_plant_change(self):
        evidence = self.evidence(self.source, fields={'stateSHA256': self.state})
        evidence['statement']['sample']['voltageV'] = '240'
        before = self.plant.export()
        with self.assertRaises(ValueError): self.adapter(lambda: evidence).execute(self.request, lambda: True)
        self.assertEqual(self.plant.export(), before)
        self.assertEqual(self.source.inspect()['sequence'], 0)

    def test_healthy_signed_samples_allow_simulated_step(self):
        seq = [0]
        def supplier():
            seq[0] += 1
            return self.evidence(self.source, sequence=seq[0], fields={'stateSHA256': self.state})
        result = self.adapter(supplier).execute(self.request, lambda: True)
        self.assertTrue(result['receipt']['applied'])
        self.assertEqual(result['after']['storedEnergyKWh'], '4.375000')
        self.assertEqual(self.source.inspect()['sequence'], 2)
