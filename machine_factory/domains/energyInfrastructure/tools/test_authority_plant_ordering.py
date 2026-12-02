import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import FencedStorageAdapter, reconcile
from writer_authority import WriterAuthority
import test_authority_execution_fence as fence_tests


class PlantOrderingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.authority = WriterAuthority.create_test_only(self.root/'authority')
        self.directory = self.authority.path.parent
        self.scope = {'inboxId': str(uuid.uuid4()), 'configurationSHA256': 'a'*64,
                      'certificateSHA256': 'b'*64, 'epoch': 'ordering.1',
                      'sourcePins': {'tools/test-fixture.py': 'c'*64}}
        self.enrollment = self.authority.enroll_test_only(self.scope)
        self.plant = DurableStorageStore.create(self.root/'plant', 'synthetic.ordering.1')
        self.adapter = FencedStorageAdapter(self.plant, lambda: self.authority.execution_fence(self.enrollment, self.scope))
        self.command = {'id': 'ordering', 'storagePowerKw': '2', 'expectedStateSHA256': self.plant.state_token()['expectedStateSHA256']}
        self.intent = CommandIntentStore.create(self.root/'intent', 'a'*64)
        self.intent.reserve({'plantBindingSHA256': self.adapter.identity(), 'command': self.command})

    def revoke_child(self):
        return fence_tests.ExecutionFenceTests.revoke_child(self)

    def test_revoke_cannot_commit_between_last_check_and_plant_commit(self):
        calls = []
        def authorize():
            calls.append(1)
            if len(calls) == 2:
                result = self.revoke_child()
                self.assertEqual(result.returncode, 23, result.stderr)
            return self.authority.is_active(self.enrollment, self.scope)
        response = self.adapter.execute(self.command, authorize)
        self.assertTrue(response['receipt']['applied'])
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.revoke_child().returncode, 0)
        before = self.plant.export()
        with self.assertRaises(ValueError):
            self.adapter.execute(self.command, authorize)
        self.assertEqual(self.plant.export(), before)

    def abrupt(self, mode):
        code = """
import json,os,sys
from writer_authority import WriterAuthority
from durable_storage import DurableStorageStore
a=WriterAuthority(sys.argv[1],sys.argv[2]); p=DurableStorageStore(sys.argv[5],sys.argv[6]); calls=[0]
with a.execution_fence(sys.argv[3],json.loads(sys.argv[4])):
    def authorize():
        calls[0]+=1
        if sys.argv[8]=='BEFORE_COMMIT' and calls[0]==2: os._exit(53)
        return a.is_active(sys.argv[3],json.loads(sys.argv[4]))
    p.step_fenced(json.loads(sys.argv[7]),authorize)
    os._exit(54)
"""
        return subprocess.run([sys.executable, '-c', code, str(self.directory), self.authority.authority_id, self.enrollment, json.dumps(self.scope), str(self.plant.path.parent), self.plant.run_id, json.dumps(self.command), mode], cwd=Path(__file__).parent, capture_output=True, text=True, timeout=15)

    def test_crash_before_commit_rolls_back_plant_and_releases_authority(self):
        before = self.plant.export()
        child = self.abrupt('BEFORE_COMMIT')
        self.assertEqual(child.returncode, 53, child.stderr)
        self.assertEqual(self.plant.export(), before)
        self.assertEqual(self.revoke_child().returncode, 0)
        self.assertEqual(reconcile(self.intent, self.plant)['result'], 'UNRESOLVED')
        self.assertEqual(self.intent.inspect()['state'], 'PENDING')

    def test_crash_after_plant_commit_preserves_completion_and_releases_authority(self):
        child = self.abrupt('AFTER_COMMIT')
        self.assertEqual(child.returncode, 54, child.stderr)
        self.assertEqual(self.revoke_child().returncode, 0)
        reopened = DurableStorageStore(self.plant.path.parent, self.plant.run_id)
        self.assertEqual(reopened.observe()['storedEnergyKWh'], '4.375000')
        self.assertEqual(reconcile(self.intent, reopened)['result'], 'MATCHING_SIMULATED_COMPLETION_FOUND')
        self.assertEqual(self.intent.inspect()['state'], 'PENDING')
