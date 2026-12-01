from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
import uuid
from contextlib import closing
from authority_bootstrap import AuthorityBootstrap
from writer_authority import WriterAuthority

class AuthorityBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.authority=WriterAuthority.create_test_only(self.root/'writers')
        self.path=self.root/'bootstrap.json';self.pin=AuthorityBootstrap.provision_test_only(self.path,self.authority)
        self.bootstrap=AuthorityBootstrap(self.path,self.pin,self.authority.path.parent)
        self.scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'boot.1','sourcePins':{'tools/test-only.py':'c'*64}}
        self.identity=self.bootstrap.admin().enroll_test_only(self.scope)
        self.service=self.bootstrap.scoped_ingress(self.scope)
    def test_reopen_requires_external_pin(self):
        again=AuthorityBootstrap(self.path,self.pin,self.authority.path.parent)
        self.assertEqual(again.authority_id,self.authority.authority_id)
        with self.assertRaises(ValueError):AuthorityBootstrap(self.path,'0'*64,self.authority.path.parent)
    def test_no_implicit_creation_or_reprovision(self):
        missing=self.root/'missing.json'
        with self.assertRaises(OSError):AuthorityBootstrap(missing,self.pin,self.authority.path.parent)
        self.assertFalse(missing.exists())
        with self.assertRaises(FileExistsError):AuthorityBootstrap.provision_test_only(self.path,self.authority)
    def test_ingress_cannot_enroll_or_block_certificates(self):
        self.assertFalse(hasattr(self.service,'enroll_test_only'))
        self.assertFalse(hasattr(self.service,'revoke_certificate'))
        self.assertTrue(self.service.is_active(self.identity,self.scope))
    def test_cross_scope_and_cross_writer_mutation_denied(self):
        other=deepcopy(self.scope);other['inboxId']=str(uuid.uuid4())
        self.assertFalse(self.service.is_active(self.identity,other))
        with self.assertRaises(ValueError):self.service.revoke(str(uuid.uuid4()))
        self.assertTrue(self.service.is_active(self.identity,self.scope))
    def test_service_can_hold_only_its_enrollment(self):
        self.service.revoke(self.identity)
        self.assertFalse(self.service.is_active(self.identity,self.scope))
    def test_bootstrap_change_invalidates_live_handle(self):
        os.chmod(self.path,0o600)
        self.assertFalse(self.service.is_active(self.identity,self.scope))
        with self.assertRaises(ValueError):self.bootstrap.admin()
    def test_owner_mismatch_refused_even_with_matching_content_hash(self):
        body=json.loads(self.path.read_text());body['ownerUid']=os.getuid()+1
        os.chmod(self.path,0o600);self.path.write_text(json.dumps(body));os.chmod(self.path,0o400)
        sha=hashlib.sha256(self.path.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):AuthorityBootstrap(self.path,sha,self.authority.path.parent)
    def test_missing_authority_is_not_recreated(self):
        self.authority.path.rename(self.authority.path.with_suffix('.parked'))
        self.assertFalse(self.service.is_active(self.identity,self.scope))
        with self.assertRaises(ValueError):AuthorityBootstrap(self.path,self.pin,self.authority.path.parent)
        self.assertFalse(self.authority.path.exists())
    def test_symlink_and_busy_authority_deny(self):
        link=self.root/'link';link.symlink_to(self.path)
        with self.assertRaises(OSError):AuthorityBootstrap(link,self.pin,self.authority.path.parent)
        with closing(sqlite3.connect(self.authority.path,isolation_level=None)) as c:
            c.execute('BEGIN EXCLUSIVE');self.assertFalse(self.service.is_active(self.identity,self.scope));c.rollback()
