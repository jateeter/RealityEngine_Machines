from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from durable_storage import DurableStorageStore, TOOLS, encode


class DurableStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / 'store'
        self.store = DurableStorageStore.create(self.directory, 'durable.test')
        self.initial_token = self.store.state_token()['expectedStateSHA256']

    def request(self, id='one', power='2'):
        return {'id': id, 'storagePowerKw': power, 'expectedStateSHA256': self.initial_token}

    def child(self, code):
        return subprocess.run([sys.executable, '-c', code, str(self.directory)], cwd=TOOLS,
                              capture_output=True, text=True, timeout=30)

    def test_restart_preserves_energy_counters_receipts_and_no_duplicate_append(self):
        receipt = self.store.step(self.request())
        self.assertTrue(receipt['applied'])
        self.assertFalse(receipt['replayed'])
        history = self.store.export()
        reopened = DurableStorageStore(self.directory, 'durable.test')
        self.assertEqual(reopened.observe(), self.store.observe())
        self.assertTrue(reopened.step(self.request())['replayed'])
        self.assertEqual(reopened.export(), history)
        with self.assertRaises(ValueError):
            reopened.step(self.request(power='1'))
        self.assertEqual(reopened.export(), history)

    def test_response_loss_after_commit_does_not_repeat_logical_execution(self):
        result = self.child("import sys,os;from durable_storage import DurableStorageStore;s=DurableStorageStore(sys.argv[1],'durable.test');s.step({'id':'lost','storagePowerKw':'2','expectedStateSHA256':s.state_token()['expectedStateSHA256']});os._exit(77)")
        self.assertEqual(result.returncode, 77)
        reopened = DurableStorageStore(self.directory, 'durable.test')
        self.assertTrue(reopened.step(self.request('lost'))['replayed'])
        self.assertEqual(len(reopened.export()['events']), 1)
        self.assertEqual(reopened.observe()['storedEnergyKWh'], '4.375000')

    def test_process_death_before_commit_rolls_back_incomplete_snapshot(self):
        before = self.store.export()
        result = self.child("import sqlite3,sys,os;from pathlib import Path;c=sqlite3.connect(Path(sys.argv[1])/'simulation.sqlite3',isolation_level=None);c.execute('BEGIN IMMEDIATE');c.execute(\"UPDATE journal SET payload='incomplete',digest='bad'\");os._exit(78)")
        self.assertEqual(result.returncode, 78)
        self.assertEqual(DurableStorageStore(self.directory, 'durable.test').export(), before)

    def test_concurrent_writer_fails_without_retry_or_effect(self):
        before = self.store.export()
        c = sqlite3.connect(self.store.path, isolation_level=None)
        try:
            c.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError):
                self.store.step(self.request())
        finally:
            c.close()
        self.assertEqual(self.store.export(), before)

    def test_fault_and_expired_clock_survive_restart_and_hold(self):
        self.store.inject_fault('PROTECTION_BLOCKED')
        self.store.advance_evaluation_clock(1001)
        s = DurableStorageStore(self.directory, 'durable.test')
        self.assertFalse(s.observe()['stateFresh'])
        self.assertFalse(s.step(self.request())['applied'])
        self.assertEqual(s.observe()['storedEnergyKWh'], None)

    def test_forged_readback_even_rehashed_rejected(self):
        self.store.step(self.request())
        with closing(sqlite3.connect(self.store.path)) as c, c:
            d = json.loads(c.execute('SELECT payload FROM journal').fetchone()[0])
            d['events'][0]['receipt']['applied'] = False
            raw = encode(d)
            c.execute('UPDATE journal SET payload=?,digest=?', (raw, hashlib.sha256(raw.encode()).hexdigest()))
        with self.assertRaises(ValueError):
            DurableStorageStore(self.directory, 'durable.test')

    def test_wrong_run_and_missing_store_cannot_reseed(self):
        with self.assertRaises(ValueError):
            DurableStorageStore(self.directory, 'different')
        with self.assertRaises(FileExistsError):
            DurableStorageStore.create(self.directory, 'durable.test')
        missing = Path(self.temp.name) / 'missing'
        missing.mkdir(mode=0o700)
        with self.assertRaises(ValueError):
            DurableStorageStore(missing, 'durable.test')
        self.assertFalse((missing / 'simulation.sqlite3').exists())

    def test_link_or_public_directory_rejected(self):
        linked = Path(self.temp.name) / 'link'
        linked.symlink_to(self.directory, target_is_directory=True)
        with self.assertRaises(ValueError):
            DurableStorageStore(linked, 'durable.test')
        self.directory.chmod(0o755)
        with self.assertRaises(ValueError):
            DurableStorageStore(self.directory, 'durable.test')
        self.directory.chmod(0o700)

    def test_unbound_step_cannot_enter_durable_history(self):
        before = self.store.export()
        with self.assertRaises(ValueError):
            self.store.step({'id': 'unbound', 'storagePowerKw': '2'})
        self.assertEqual(self.store.export(), before)

    def test_invalid_request_keeps_history_and_control_denied(self):
        before = self.store.export()
        with self.assertRaises(ValueError):
            self.store.step(self.request() | {'command': 'execute'})
        self.assertEqual(self.store.export(), before)
        receipt = self.store.step(self.request())
        self.assertTrue(receipt['simulationOnly'])
        self.assertEqual(receipt['controlAction'], 'DENY')
        self.assertEqual(receipt['behavioralCasesRun'], 0)


if __name__ == '__main__':
    unittest.main()
