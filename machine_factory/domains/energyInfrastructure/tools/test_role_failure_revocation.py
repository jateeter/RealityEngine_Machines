import tempfile,time,unittest
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from authenticated_observation_ingress import WriterGrant
from authority_bootstrap import AuthorityBootstrap
from writer_authority import WriterAuthority
from role_failure_revocation import revoke_role_scope
class HeldRoleRevocationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name);self.authority=WriterAuthority.create_test_only(self.directory/'authority')
        self.scope={'inboxId':'00000000-0000-0000-0000-000000000001','configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'role.failure.1','sourcePins':{'tools/test.py':'c'*64}}
        self.identity=self.authority.enroll_test_only(self.scope)
        self.grant=WriterGrant(self.scope['inboxId'],self.scope['configurationSHA256'],self.scope['certificateSHA256'],self.scope['epoch'],tuple(self.scope['sourcePins'].items()),1000,time.monotonic()+60,self.authority,self.identity)
    def test_same_thread_revocation_commits_after_plant_like_exception(self):
        with self.assertRaises(RuntimeError):
            with self.authority.execution_fence(self.identity,self.scope):
                revoke_role_scope(self.grant);self.assertFalse(self.grant.durable_active());raise RuntimeError('plant refused and rolled back')
        reopened=WriterAuthority(self.directory/'authority',self.authority.authority_id);self.assertFalse(reopened.is_active(self.identity,self.scope))
    def test_unfenced_revocation_is_normal_durable_write(self):
        revoke_role_scope(self.grant);self.assertFalse(self.grant.durable_active())
    def test_scoped_handle_cannot_substitute_enrollment_or_scope(self):
        path=self.directory/'bootstrap';pin=AuthorityBootstrap.provision_test_only(path,self.authority);boot=AuthorityBootstrap(path,pin,self.directory/'authority');handle=boot.scoped_ingress(self.scope)
        grant=replace(self.grant,authority=handle)
        with self.authority.execution_fence(self.identity,self.scope):
            with self.assertRaises(ValueError):revoke_role_scope(replace(grant,epoch='other'))
            self.assertTrue(grant.durable_active());revoke_role_scope(grant)
        self.assertFalse(grant.durable_active())
    def test_other_thread_busy_is_surfaced_not_acknowledged(self):
        import sqlite3
        with self.authority.execution_fence(self.identity,self.scope):
            with ThreadPoolExecutor(max_workers=1) as pool:
                with self.assertRaises(sqlite3.OperationalError):pool.submit(revoke_role_scope,self.grant).result(timeout=5)
            self.assertTrue(self.grant.durable_active())
    def test_forged_grant_type_refused(self):
        with self.assertRaises(ValueError):revoke_role_scope(object())
if __name__=='__main__':unittest.main()
