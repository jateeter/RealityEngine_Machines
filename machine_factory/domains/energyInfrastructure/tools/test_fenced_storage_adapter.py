from pathlib import Path
import tempfile
import unittest
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import FencedStorageAdapter, reconcile


class FencedPlantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plant = DurableStorageStore.create(self.root/'plant', 'synthetic.fenced.plant.1')
        self.adapter = FencedStorageAdapter(self.plant)
        self.intent = CommandIntentStore.create(self.root/'intent', 'a'*64)
        self.command = {'id': 'dispatch', 'storagePowerKw': '2', 'expectedStateSHA256': self.plant.state_token()['expectedStateSHA256']}
        self.record = {'plantBindingSHA256': self.adapter.identity(), 'command': self.command}

    def test_authority_lost_during_solver_rolls_back_plant(self):
        before = self.plant.export()
        calls = []
        def authorize():
            calls.append(1)
            return len(calls) == 1
        with self.assertRaises(ValueError):
            self.adapter.execute(self.command, authorize)
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.plant.export(), before)

    def test_denied_at_entry_never_evaluates_step(self):
        from unittest.mock import patch
        import durable_storage
        real = durable_storage.evaluate
        operations = []
        def observed(*args, **kwargs):
            operations.append(args[1])
            return real(*args, **kwargs)
        with patch.object(durable_storage, 'evaluate', side_effect=observed), self.assertRaises(ValueError):
            self.adapter.execute(self.command, lambda: False)
        self.assertNotIn('STEP', operations)
        self.assertEqual(self.plant.observe()['storedEnergyKWh'], '5.000000')

    def test_completion_can_be_reconciled_without_ack_or_replay(self):
        self.intent.reserve(self.record)
        response = self.adapter.execute(self.command, lambda: True)
        self.assertTrue(response['receipt']['applied'])
        reopened = DurableStorageStore(self.plant.path.parent, self.plant.run_id)
        before = reopened.export()
        result = reconcile(self.intent, reopened)
        self.assertEqual(result['result'], 'MATCHING_SIMULATED_COMPLETION_FOUND')
        self.assertEqual(result['intent']['state'], 'PENDING')
        self.assertFalse(result['permissionRestored'])
        self.assertFalse(result['commandRetried'])
        self.assertEqual(reopened.export(), before)
        self.assertEqual(reopened.observe()['storedEnergyKWh'], '4.375000')

    def test_no_completion_remains_unresolved(self):
        self.intent.reserve(self.record)
        self.assertEqual(reconcile(self.intent, self.plant)['result'], 'UNRESOLVED')
        self.assertEqual(self.intent.inspect()['state'], 'PENDING')

    def test_other_plant_cannot_supply_completion(self):
        self.intent.reserve(self.record)
        other = DurableStorageStore.create(self.root/'other-plant', self.plant.run_id)
        with self.assertRaises(ValueError):
            reconcile(self.intent, other)

    def test_stale_snapshot_does_not_change_plant(self):
        self.plant.advance_evaluation_clock(1)
        before = self.plant.export()
        response = self.adapter.execute(self.command, lambda: True)
        self.assertFalse(response['receipt']['applied'])
        self.assertEqual(self.plant.observe()['storedEnergyKWh'], '5.000000')
        # A rejected STEP is recorded, but no new simulated energy interval exists.
        self.assertEqual(len(self.plant.export()['events']), len(before['events'])+1)
        self.assertIsNone(response['receipt']['meterInterval'])

    def test_abrupt_exit_after_plant_commit_is_reconciled_without_retry(self):
        import json
        import subprocess
        import sys
        self.intent.reserve(self.record)
        code = "from durable_storage import DurableStorageStore; import os,json,sys; p=DurableStorageStore(sys.argv[1],sys.argv[2]); p.step_fenced(json.loads(sys.argv[3]),lambda:True); os._exit(49)"
        child = subprocess.run([sys.executable, '-c', code, str(self.plant.path.parent), self.plant.run_id, json.dumps(self.command)], cwd=Path(__file__).parent)
        self.assertEqual(child.returncode, 49)
        reopened = DurableStorageStore(self.plant.path.parent, self.plant.run_id)
        self.assertEqual(self.intent.inspect()['state'], 'PENDING')
        before = reopened.export()
        self.assertEqual(reconcile(self.intent, reopened)['result'], 'MATCHING_SIMULATED_COMPLETION_FOUND')
        self.assertEqual(reopened.export(), before)
        self.assertEqual(self.intent.inspect()['state'], 'PENDING')

    def test_callback_exception_rolls_back(self):
        before = self.plant.export()
        def failure():
            raise OSError('Authority unavailable')
        with self.assertRaises(OSError):
            self.adapter.execute(self.command, failure)
        self.assertEqual(self.plant.export(), before)
