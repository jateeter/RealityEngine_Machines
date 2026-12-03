from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from command_intent_store import CommandIntentStore

SCOPE = 'a'*64
COMMAND = {'id': 'scoped-discharge', 'storagePowerKw': '2', 'expectedStateSHA256': 'b'*64}

class IntentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)/'intent'
        self.store = CommandIntentStore.create(self.directory, SCOPE)

    def test_pending_survives_reopen_and_blocks_second_handle(self):
        self.store.reserve(COMMAND)
        other = CommandIntentStore(self.directory, SCOPE)
        self.assertEqual(other.inspect()['state'], 'PENDING')
        with self.assertRaises(ValueError):
            other.reserve(COMMAND)

    def test_acknowledgement_and_conflicting_command(self):
        self.store.reserve(COMMAND)
        with self.assertRaises(ValueError):
            self.store.acknowledge({**COMMAND, 'storagePowerKw': '3'}, {'readback': 'wrong'})
        self.assertEqual(self.store.inspect()['state'], 'PENDING')
        self.store.acknowledge(COMMAND, {'simulationOnly': True, 'readback': 'unit-fixture'})
        self.assertEqual(CommandIntentStore(self.directory, SCOPE).inspect()['state'], 'ACKNOWLEDGED')
        with self.assertRaises(ValueError):
            self.store.reserve(COMMAND)

    def test_abrupt_exit_preserves_consumed_slot(self):
        code = "from command_intent_store import CommandIntentStore; import json,os,sys; CommandIntentStore(sys.argv[1],sys.argv[2]).reserve(json.loads(sys.argv[3])); os._exit(47)"
        result = subprocess.run([sys.executable, '-c', code, str(self.directory), SCOPE, json.dumps(COMMAND)], cwd=Path(__file__).parent)
        self.assertEqual(result.returncode, 47)
        self.assertEqual(CommandIntentStore(self.directory, SCOPE).inspect()['state'], 'PENDING')
        with self.assertRaises(ValueError):
            self.store.reserve(COMMAND)

    def test_missing_does_not_reseed(self):
        with self.assertRaises(ValueError):
            CommandIntentStore(Path(self.temp.name), SCOPE)

    def test_wrong_scope_and_create_existing_refused(self):
        with self.assertRaises(ValueError):
            CommandIntentStore(self.directory, 'b'*64)
        with self.assertRaises(FileExistsError):
            CommandIntentStore.create(self.directory, SCOPE)

    def test_corruption_fails_closed(self):
        self.store.reserve(COMMAND)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("UPDATE intent SET command_sha='wrong'")
        with self.assertRaises(ValueError):
            CommandIntentStore(self.directory, SCOPE)

    def test_writer_contention_prevents_reserve(self):
        db = sqlite3.connect(self.store.path)
        self.addCleanup(db.close)
        db.execute('BEGIN IMMEDIATE')
        with self.assertRaises(sqlite3.OperationalError):
            self.store.reserve(COMMAND)
        db.rollback()
        self.assertIsNone(self.store.inspect())

    def test_private_file_required(self):
        self.store.path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.store.inspect()
