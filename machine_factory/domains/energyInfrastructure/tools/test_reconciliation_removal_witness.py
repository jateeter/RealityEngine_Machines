"""Real authority SQLite tests; fabricated native objects never qualify."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sqlite3,tempfile,unittest,uuid
from unittest.mock import patch
import writer_authority as policy
from authenticated_observation_ingress import source_pins
from process_reconciliation import revision
from reconciliation_removal_witness import read_revocation,revocation_snapshot,NativeRemovalWitness,validate_witness


class RevocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.authority=policy.WriterAuthority.create_test_only(self.root/'authority')
        self.scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'removal.test','sourcePins':dict(source_pins())}
        self.identity=self.authority.enroll_test_only(self.scope);self.rev=revision(self.scope,self.identity,self.authority.authority_id)
    def args(self):return self.authority.path.parent,self.authority.authority_id,self.identity,self.scope,self.rev
    def read(self):return read_revocation(*self.args())
    def test_active_enrollment_never_becomes_revoked_by_read(self):
        before=self.authority.path.read_bytes();r=self.read();self.assertFalse(r['terminalRevocationPresent']);self.assertEqual(r['revocationStatus'],'NO_COMMITTED_REVOCATION');self.assertEqual(before,self.authority.path.read_bytes())
    def test_explicit_revocation_read_is_byte_preserving(self):
        self.authority.revoke(self.identity);before=self.authority.path.read_bytes();r=self.read();self.assertTrue(r['terminalRevocationPresent']);self.assertEqual(r['revocationStatus'],'ENROLLMENT_REVOKED');self.assertEqual(before,self.authority.path.read_bytes())
    def test_certificate_block_is_distinct_terminal_record(self):
        self.authority.revoke_certificate(self.scope['certificateSHA256']);r=self.read();self.assertTrue(r['terminalRevocationPresent']);self.assertEqual(r['revocationStatus'],'CERTIFICATE_BLOCKED')
    def test_expiry_without_committed_revocation_does_not_qualify(self):
        with patch.object(policy,'now',return_value='2026-01-01T00:00:00.000Z'):
            store=policy.WriterAuthority.create_test_only(self.root/'expired');identity=store.enroll_test_only(self.scope,valid_for_ms=1)
        r=read_revocation(store.path.parent,store.authority_id,identity,self.scope,revision(self.scope,identity,store.authority_id));self.assertFalse(r['terminalRevocationPresent'])
        with closing(store.connect()) as db:self.assertEqual(db.execute('SELECT count(*) FROM revocations').fetchone()[0],0)
    def test_foreign_authority_enrollment_and_revision_refuse(self):
        for index in [1,2,4]:
            args=list(self.args());args[index]=str(uuid.uuid4()) if index in [1,2] else 'f'*64
            with self.subTest(index=index),self.assertRaises(ValueError):read_revocation(*args)
    def test_source_pin_substitution_refuses(self):
        scope=deepcopy(self.scope);scope['sourcePins'][next(iter(scope['sourcePins']))]='f'*64
        with self.assertRaises(ValueError):read_revocation(self.authority.path.parent,self.authority.authority_id,self.identity,scope,self.rev)
    def test_corrupt_revocation_reason_refuses(self):
        self.authority.revoke(self.identity)
        with closing(self.authority.connect()) as db:db.execute("UPDATE revocations SET reason='caller-approved'")
        with self.assertRaises(ValueError):self.read()
    def test_authority_read_lock_prevents_revocation_commit(self):
        with revocation_snapshot(*self.args()) as proof:
            self.assertFalse(proof['terminalRevocationPresent'])
            with self.assertRaises(sqlite3.OperationalError):self.authority.revoke(self.identity)
        self.assertFalse(self.read()['terminalRevocationPresent'])
    def test_missing_authority_is_never_created(self):
        self.authority.path.rename(self.root/'parked.sqlite3')
        with self.assertRaises(ValueError):self.read()
        self.assertFalse(self.authority.path.exists())
    def test_unavailable_and_clock_regressed_authority_refuse(self):
        with closing(self.authority.connect()) as db:
            db.execute('BEGIN EXCLUSIVE')
            with self.assertRaises(sqlite3.OperationalError):self.read()
            db.rollback()
        with patch('reconciliation_removal_witness.now',return_value='2000-01-01T00:00:00.000Z'),self.assertRaises(ValueError):self.read()
    def test_caller_native_objects_are_not_witnesses(self):
        with self.assertRaises(ValueError):NativeRemovalWitness(object(),object())
    def test_metadata_only_or_promoted_native_receipts_refuse(self):
        # Contract-negative fixtures, never native execution evidence.
        for value in [{'nativePeCoreSourceRegistered':False},{'kind':'TEST_ONLY_SAME_OWNER_CPP_REMOVAL_WITNESS','allSourcesRemoved':True},{}]:
            with self.assertRaises(ValueError):validate_witness(value)


if __name__=='__main__':unittest.main()
