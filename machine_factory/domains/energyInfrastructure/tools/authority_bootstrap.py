"""Pinned local bootstrap and scoped handles; not a remote admin authentication API."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sqlite3
from observation_inbox import ROOT, encode, digest
from writer_authority import WriterAuthority

class AuthorityBootstrap:
    @classmethod
    def provision_test_only(cls,path,authority):
        path=Path(path)
        cls._directory(path.parent)
        body=encode({'schemaVersion':'1.0.0','kind':'TEST_ONLY_LOCAL_AUTHORITY_BOOTSTRAP',
                     'authorityId':authority.authority_id,'ownerUid':os.getuid(),
                     'policy':'OWNER_ADMIN_AND_SCOPE_BOUND_INGRESS'}).encode()
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        try:
            with os.fdopen(fd,'wb') as stream:stream.write(body);stream.flush();os.fsync(stream.fileno())
        except BaseException:raise
        return hashlib.sha256(body).hexdigest()
    @staticmethod
    def _directory(path):
        path=Path(path)
        if path.is_symlink():raise ValueError('Bootstrap directory cannot be symlink')
        resolved=path.resolve(strict=True);s=resolved.stat()
        if resolved.is_relative_to(ROOT) or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
            raise ValueError('Bootstrap requires private external owner directory')
    def __init__(self,path,expected_sha256,authority_directory):
        if not isinstance(expected_sha256,str) or not re.fullmatch('[0-9a-f]{64}',expected_sha256):raise ValueError('External bootstrap pin required')
        self.path=Path(path);self.expected_sha256=expected_sha256;self.authority_directory=Path(authority_directory)
        data=self.check();self.authority_id=data['authorityId']
        WriterAuthority(self.authority_directory,self.authority_id)
    def check(self):
        self._directory(self.path.parent)
        fd=os.open(self.path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            s=os.fstat(stream.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or stat.S_IMODE(s.st_mode)!=0o400 or not 1<=s.st_size<=4096:
                raise ValueError('Unsafe bootstrap file')
            body=stream.read(4097)
        if hashlib.sha256(body).hexdigest()!=self.expected_sha256:raise ValueError('Bootstrap pin mismatch')
        data=json.loads(body)
        if (set(data)!={'schemaVersion','kind','authorityId','ownerUid','policy'} or data['schemaVersion']!='1.0.0' or
            data['kind']!='TEST_ONLY_LOCAL_AUTHORITY_BOOTSTRAP' or type(data['ownerUid']) is not int or data['ownerUid']!=os.getuid() or
            data['policy']!='OWNER_ADMIN_AND_SCOPE_BOUND_INGRESS' or (hasattr(self,'authority_id') and data['authorityId']!=self.authority_id)):
            raise ValueError('Bootstrap owner or policy mismatch')
        return data
    def admin(self):
        self.check();return LocalAuthorityAdmin(self)
    def scoped_ingress(self,scope):
        self.check();authority=WriterAuthority(self.authority_directory,self.authority_id)
        identity=authority.authorize_scope(scope)
        return ScopedIngressAuthority(self,scope,identity)

class LocalAuthorityAdmin:
    def __init__(self,bootstrap):self._bootstrap=bootstrap
    def _authority(self):
        self._bootstrap.check();return WriterAuthority(self._bootstrap.authority_directory,self._bootstrap.authority_id)
    def enroll_test_only(self,scope,valid_for_ms=3600000):return self._authority().enroll_test_only(scope,valid_for_ms)
    def revoke(self,identity,reason='OWNER_REVOKED'):return self._authority().revoke(identity,reason)
    def revoke_certificate(self,certificate):return self._authority().revoke_certificate(certificate)

class ScopedIngressAuthority:
    def __init__(self,bootstrap,scope,identity):
        self._bootstrap=bootstrap;self._scope_digest=digest(scope);self._identity=identity
        self.authority_id=bootstrap.authority_id
    def _authority(self):
        self._bootstrap.check();return WriterAuthority(self._bootstrap.authority_directory,self.authority_id)
    def authorize_scope(self,scope):
        if digest(scope)!=self._scope_digest:raise ValueError('Ingress scope substitution denied')
        identity=self._authority().authorize_scope(scope)
        if identity!=self._identity:raise ValueError('Enrollment substitution denied')
        return identity
    def is_active(self,identity,scope):
        try:return identity==self._identity and self.authorize_scope(scope)==identity
        except (OSError,ValueError,TypeError,sqlite3.Error):return False
    def revoke(self,identity,reason='INGRESS_FAILURE'):
        if identity!=self._identity:raise ValueError('Cross-writer revocation denied')
        return self._authority().revoke(identity,reason)

    def execution_fence(self, identity, scope):
        if identity != self._identity or digest(scope) != self._scope_digest:
            raise ValueError('Cross-writer execution fence denied')
        return self._authority().execution_fence(identity, scope)
