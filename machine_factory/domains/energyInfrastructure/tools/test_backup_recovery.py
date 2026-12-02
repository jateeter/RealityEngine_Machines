from pathlib import Path
import hashlib
import tempfile
import unittest
from backup_recovery import recover_test_only


class BackupInputBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.snapshot = self.root/'snapshot.json'
        self.snapshot.write_bytes(b'{}')
        self.snapshot.chmod(0o400)
        self.destination = self.root/'recovered'

    def reject(self, pin, message):
        with self.assertRaisesRegex(ValueError,message):
            recover_test_only(self.snapshot,pin,self.destination,{})
        self.assertFalse(self.destination.exists())

    def test_external_pin_cannot_be_omitted(self):
        self.reject(None,'Independent backup pin required')

    def test_whitespace_changes_exact_archive_pin(self):
        pin = hashlib.sha256(b'{}').hexdigest()
        self.snapshot.chmod(0o600)
        self.snapshot.write_bytes(b'{ }')
        self.snapshot.chmod(0o400)
        self.reject(pin,'Backup pin mismatch')

    def test_writable_archive_refused_before_recovery(self):
        self.snapshot.chmod(0o600)
        self.reject(hashlib.sha256(b'{}').hexdigest(),'Unsafe backup file')

    def test_pinned_unknown_format_does_not_create_destination(self):
        self.reject(hashlib.sha256(b'{}').hexdigest(),'Unsupported backup envelope')

    def test_hardlinked_archive_refused(self):
        (self.root/'alias').hardlink_to(self.snapshot)
        self.reject(hashlib.sha256(b'{}').hexdigest(),'Unsafe backup file')
