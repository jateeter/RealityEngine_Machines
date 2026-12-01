from contextlib import closing
from copy import deepcopy
from pathlib import Path
import os
import sqlite3
import tempfile
import unittest
import uuid
from unittest.mock import patch
import writer_authority as authority

class WriterAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.directory=Path(self.tmp.name)/'writers';self.store=authority.WriterAuthority.create_test_only(self.directory)
        self.scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'boot.1','sourcePins':{'tools/test-only.py':'c'*64}}
    def test_explicit_enrollment_required_and_reopen_pins_identity(self):
        self.assertFalse(self.store.is_active(str(uuid.uuid4()),self.scope))
        identity=self.store.enroll_test_only(self.scope)
        reopened=authority.WriterAuthority(self.directory,self.store.authority_id)
        self.assertTrue(reopened.is_active(identity,self.scope))
        with self.assertRaises(ValueError):authority.WriterAuthority(self.directory,str(uuid.uuid4()))
    def test_committed_revocation_survives_reopen_and_no_reactivation(self):
        identity=self.store.enroll_test_only(self.scope);self.store.revoke(identity)
        reopened=authority.WriterAuthority(self.directory,self.store.authority_id)
        self.assertFalse(reopened.is_active(identity,self.scope))
        with self.assertRaises(ValueError):reopened.authorize_scope(self.scope)
        with self.assertRaises(ValueError):reopened.enroll_test_only(self.scope)
        changed=deepcopy(self.scope);changed['inboxId']=str(uuid.uuid4())
        with self.assertRaises(ValueError):reopened.enroll_test_only(changed)
    def test_revoking_certificate_blocks_new_epoch_and_existing_grants(self):
        identity=self.store.enroll_test_only(self.scope);self.store.revoke_certificate(self.scope['certificateSHA256'])
        self.assertFalse(self.store.is_active(identity,self.scope))
        new=deepcopy(self.scope);new['epoch']='boot.2'
        with self.assertRaises(ValueError):self.store.enroll_test_only(new)
    def test_new_epoch_requires_explicit_enrollment(self):
        identity=self.store.enroll_test_only(self.scope);self.store.revoke(identity)
        new=deepcopy(self.scope);new['epoch']='boot.2'
        with self.assertRaises(ValueError):self.store.authorize_scope(new)
        second=self.store.enroll_test_only(new);self.assertTrue(self.store.is_active(second,new))
    def test_expiry_is_terminal_and_clock_rollback_does_not_restore(self):
        with patch.object(authority,'now',return_value='2026-12-01T02:00:00.000Z'):
            # Separate deterministic-clock authority to avoid regressing the setup clock.
            store=authority.WriterAuthority.create_test_only(Path(self.tmp.name)/'timed')
            identity=store.enroll_test_only(self.scope,valid_for_ms=100)
        with patch.object(authority,'now',return_value='2026-12-01T02:00:00.100Z'):
            self.assertFalse(store.is_active(identity,self.scope))
        with patch.object(authority,'now',return_value='2026-12-01T02:00:00.050Z'):
            self.assertFalse(store.is_active(identity,self.scope))
        reopened=authority.WriterAuthority(store.path.parent,store.authority_id)
        with self.assertRaises(ValueError):reopened.authorize_scope(self.scope)
    def test_scope_and_source_pin_changes_refused(self):
        identity=self.store.enroll_test_only(self.scope)
        for key,value in [('inboxId',str(uuid.uuid4())),('configurationSHA256','d'*64),('sourcePins',{'tools/test-only.py':'e'*64})]:
            changed=deepcopy(self.scope);changed[key]=value
            self.assertFalse(self.store.is_active(identity,changed))
    def test_missing_store_never_recreated(self):
        identity=self.store.enroll_test_only(self.scope)
        parked=self.store.path.with_suffix('.parked');self.store.path.rename(parked)
        self.assertFalse(self.store.is_active(identity,self.scope));self.assertFalse(self.store.path.exists())
    def test_database_busy_is_fail_closed(self):
        identity=self.store.enroll_test_only(self.scope)
        with closing(sqlite3.connect(self.store.path,isolation_level=None)) as c:
            c.execute('BEGIN EXCLUSIVE')
            self.assertFalse(self.store.is_active(identity,self.scope))
            c.rollback()
    def test_world_readable_database_and_link_refused(self):
        identity=self.store.enroll_test_only(self.scope);os.chmod(self.store.path,0o644)
        self.assertFalse(self.store.is_active(identity,self.scope));os.chmod(self.store.path,0o600)
        target=self.directory/'linked';target.symlink_to(self.directory)
        with self.assertRaises(ValueError):authority.WriterAuthority(target,self.store.authority_id)
    def test_duplicate_create_and_invalid_scope_refused(self):
        with self.assertRaises(FileExistsError):authority.WriterAuthority.create_test_only(self.directory)
        for mutation in [lambda s:s.update(approved=True),lambda s:s.update(certificateSHA256='bad'),lambda s:s.update(epoch='bad epoch')]:
            s=deepcopy(self.scope);mutation(s)
            with self.assertRaises(ValueError):self.store.enroll_test_only(s)
    def test_emergency_revocation_survives_clock_regression(self):
        identity=self.store.enroll_test_only(self.scope)
        with patch.object(authority,'now',return_value='2000-01-01T00:00:00.000Z'):
            self.assertFalse(self.store.is_active(identity,self.scope))
            self.store.revoke(identity)
        self.assertFalse(self.store.is_active(identity,self.scope))
    def test_replaced_database_cannot_match_pinned_authority_identity(self):
        identity=self.store.enroll_test_only(self.scope)
        self.store.path.rename(self.store.path.with_suffix('.parked'))
        replacement=authority.WriterAuthority.create_test_only(self.directory)
        self.assertNotEqual(replacement.authority_id,self.store.authority_id)
        self.assertFalse(self.store.is_active(identity,self.scope))

    def test_malformed_enrollment_lifetime_is_fail_closed(self):
        identity=self.store.enroll_test_only(self.scope)
        with closing(sqlite3.connect(self.store.path)) as c,c:
            c.execute('UPDATE enrollments SET expires_ms=issued_ms+3600001 WHERE id=?',(identity,))
        self.assertFalse(self.store.is_active(identity,self.scope))

    def test_expiry_during_lookup_is_recorded_before_return(self):
        start='2026-12-01T02:00:00.000Z';end='2026-12-01T02:00:00.150Z'
        with patch.object(authority,'now',return_value=start):
            store=authority.WriterAuthority.create_test_only(Path(self.tmp.name)/'post-commit')
            identity=store.enroll_test_only(self.scope,valid_for_ms=100)
        with patch.object(authority,'now',side_effect=[start,end,end]):
            self.assertFalse(store.is_active(identity,self.scope))
        with patch.object(authority,'now',return_value=end):
            with self.assertRaises(ValueError):store.authorize_scope(self.scope)
