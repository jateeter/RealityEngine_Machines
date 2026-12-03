from contextlib import closing
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
from writer_authority import WriterAuthority


class ExecutionFenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)/'authority'
        self.authority = WriterAuthority.create_test_only(self.directory)
        self.scope = {'inboxId': str(uuid.uuid4()), 'configurationSHA256': 'a'*64,
                      'certificateSHA256': 'b'*64, 'epoch': 'execution.1',
                      'sourcePins': {'tools/test-fixture.py': 'c'*64}}
        self.enrollment = self.authority.enroll_test_only(self.scope)

    def revoke_child(self):
        code = """
import sqlite3,sys
from writer_authority import WriterAuthority
try:
    WriterAuthority(sys.argv[1],sys.argv[2]).revoke(sys.argv[3])
except sqlite3.OperationalError as error:
    if error.sqlite_errorcode not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED): raise
    sys.exit(23)
"""
        return subprocess.run([sys.executable, '-c', code, str(self.directory), self.authority.authority_id, self.enrollment], cwd=Path(__file__).parent, capture_output=True, text=True, timeout=10)

    def test_revocation_serializes_before_or_after_fence(self):
        with self.authority.execution_fence(self.enrollment, self.scope):
            # An independently constructed same-thread owner handle reuses the held transaction.
            other = WriterAuthority(self.directory, self.authority.authority_id)
            self.assertTrue(other.is_active(self.enrollment, self.scope))
            child = self.revoke_child()
            self.assertEqual(child.returncode, 23, child.stderr)
            self.assertTrue(other.is_active(self.enrollment, self.scope))
        child = self.revoke_child()
        self.assertEqual(child.returncode, 0, child.stderr)
        with self.assertRaises(ValueError):
            with self.authority.execution_fence(self.enrollment, self.scope):
                self.fail('Committed revocation entered execution fence')

    def test_certificate_revocation_is_also_fenced(self):
        with self.authority.execution_fence(self.enrollment, self.scope):
            with self.assertRaises(sqlite3.OperationalError):
                self.authority.revoke_certificate(self.scope['certificateSHA256'])
        self.authority.revoke_certificate(self.scope['certificateSHA256'])
        self.assertFalse(self.authority.is_active(self.enrollment, self.scope))

    def test_exception_releases_lock_and_thread_local_state(self):
        with self.assertRaises(RuntimeError):
            with self.authority.execution_fence(self.enrollment, self.scope):
                raise RuntimeError('Interrupted evaluation')
        self.assertTrue(self.authority.is_active(self.enrollment, self.scope))
        self.assertEqual(self.revoke_child().returncode, 0)

    def test_nested_and_wrong_enrollment_refused(self):
        with self.authority.execution_fence(self.enrollment, self.scope):
            with self.assertRaises(ValueError):
                with self.authority.execution_fence(self.enrollment, self.scope):
                    pass
        with self.assertRaises(ValueError):
            with self.authority.execution_fence(str(uuid.uuid4()), self.scope):
                pass

    def test_other_thread_fails_closed_without_shared_connection(self):
        from concurrent.futures import ThreadPoolExecutor
        with self.authority.execution_fence(self.enrollment, self.scope):
            with ThreadPoolExecutor(max_workers=1) as executor:
                self.assertFalse(executor.submit(self.authority.is_active, self.enrollment, self.scope).result(timeout=5))

    def test_abrupt_holder_exit_releases_sqlite_reservation(self):
        code = """
import json,os,sys
from writer_authority import WriterAuthority
a=WriterAuthority(sys.argv[1],sys.argv[2])
with a.execution_fence(sys.argv[3],json.loads(sys.argv[4])):
    os._exit(51)
"""
        result = subprocess.run([sys.executable, '-c', code, str(self.directory), self.authority.authority_id, self.enrollment, json.dumps(self.scope)], cwd=Path(__file__).parent, timeout=10)
        self.assertEqual(result.returncode, 51)
        self.assertEqual(self.revoke_child().returncode, 0)

    def test_expiry_observed_inside_failed_fence_is_terminal(self):
        from unittest.mock import patch
        import writer_authority
        with patch.object(writer_authority, 'now', return_value='2026-12-01T02:00:00.000Z'):
            timed = WriterAuthority.create_test_only(Path(self.temp.name)/'timed')
            enrollment = timed.enroll_test_only(self.scope, valid_for_ms=100)
            with self.assertRaises(RuntimeError):
                with timed.execution_fence(enrollment, self.scope):
                    with patch.object(writer_authority, 'now', return_value='2026-12-01T02:00:00.100Z'):
                        self.assertFalse(timed.is_active(enrollment, self.scope))
                    raise RuntimeError('Plant evaluation aborted')
        with closing(sqlite3.connect(timed.path)) as db, db:
            self.assertEqual(db.execute('SELECT reason FROM revocations WHERE enrollment=?', (enrollment,)).fetchone(), ('ENROLLMENT_EXPIRED',))
        with patch.object(writer_authority, 'now', return_value='2026-12-01T02:00:00.050Z'):
            self.assertFalse(timed.is_active(enrollment, self.scope))
