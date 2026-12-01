"""Private durable TEST_ONLY writer policy. No production enrollment endpoint.

Only explicit owner calls enroll. Committed epoch/certificate revocations survive
ordinary reopen; privileged database rollback/reset is outside this protection.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import uuid
from observation_inbox import ROOT, digest, encode, milliseconds, now

REASONS={'OWNER_REVOKED','INGRESS_FAILURE','CERTIFICATE_COMPROMISED','ENROLLMENT_EXPIRED'}

def location(directory,create=False):
    directory=Path(directory)
    if directory.is_symlink():raise ValueError('Authority directory cannot be a symlink')
    if create:directory.mkdir(mode=0o700,parents=False,exist_ok=True)
    directory=directory.resolve(strict=True);s=directory.stat()
    if directory.is_relative_to(ROOT) or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise ValueError('Authority requires private external owner directory')
    path=directory/'writers.sqlite3'
    if path.exists() or path.is_symlink():
        s=path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077:
            raise ValueError('Authority requires private regular database')
    return path

def validate_scope(scope):
    if not isinstance(scope,dict) or set(scope)!={'inboxId','configurationSHA256','certificateSHA256','epoch','sourcePins'} or len(encode(scope))>16384:
        raise ValueError('Invalid enrollment scope')
    if not isinstance(scope['inboxId'],str) or str(uuid.UUID(scope['inboxId']))!=scope['inboxId'] or not isinstance(scope['epoch'],str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',scope['epoch']):
        raise ValueError('Invalid enrollment identity')
    pins=scope['sourcePins']
    if not isinstance(pins,dict) or not 1<=len(pins)<=32 or any(not isinstance(k,str) or len(k)>200 for k in pins):raise ValueError('Invalid scope source pins')
    for value in [scope['configurationSHA256'],scope['certificateSHA256'],*pins.values()]:
        if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):raise ValueError('Invalid enrollment digest')

class WriterAuthority:
    def __init__(self,directory,authority_id):
        if not isinstance(authority_id,str) or str(uuid.UUID(authority_id))!=authority_id:raise ValueError('Authority identity required')
        self.path=location(directory);self.authority_id=authority_id
        with closing(self.connect()) as c:self.meta(c)
    @staticmethod
    def configure(c):
        c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA foreign_keys=ON')
        c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL')
    @classmethod
    def create_test_only(cls,directory):
        path=location(directory,True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);os.close(fd)
        identity=str(uuid.uuid4())
        with closing(sqlite3.connect(path,isolation_level=None,timeout=0)) as c:
            cls.configure(c);c.execute('BEGIN IMMEDIATE')
            c.execute('CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL, authority TEXT NOT NULL, last_seen_ms INTEGER NOT NULL)')
            c.execute('CREATE TABLE enrollments (id TEXT PRIMARY KEY, certificate TEXT NOT NULL, epoch TEXT NOT NULL, scope TEXT NOT NULL, digest TEXT NOT NULL, issued_ms INTEGER NOT NULL, expires_ms INTEGER NOT NULL, UNIQUE(certificate,epoch))')
            c.execute('CREATE TABLE revocations (enrollment TEXT PRIMARY KEY REFERENCES enrollments(id), reason TEXT NOT NULL, at_ms INTEGER NOT NULL)')
            c.execute('CREATE TABLE blocked_certificates (certificate TEXT PRIMARY KEY, reason TEXT NOT NULL, at_ms INTEGER NOT NULL)')
            c.execute('INSERT INTO meta VALUES(1,1,?,?)',(identity,milliseconds(now())));c.commit()
        return cls(directory,identity)
    def connect(self):
        path=location(self.path.parent)
        if not path.is_file():raise ValueError('Authority database missing; refusing implicit recreation')
        c=sqlite3.connect(path,isolation_level=None,timeout=0)
        try:self.configure(c)
        except BaseException:c.close();raise
        return c
    def meta(self,c):
        row=c.execute('SELECT version,authority,last_seen_ms FROM meta WHERE id=1').fetchone()
        if not row or row[0]!=1 or row[1]!=self.authority_id or type(row[2]) is not int or row[2]<0:
            raise ValueError('Authority identity/schema/clock mismatch')
        return row[2]
    def tick(self,c,revoking=False):
        previous=self.meta(c);at=milliseconds(now())
        if at<previous and not revoking:raise ValueError('Authority clock regressed')
        at=max(at,previous);c.execute('UPDATE meta SET last_seen_ms=? WHERE id=1',(at,));return at
    def enroll_test_only(self,scope,valid_for_ms=3600000):
        validate_scope(scope)
        if type(valid_for_ms) is not int or not 1<=valid_for_ms<=3600000:raise ValueError('Invalid enrollment lifetime')
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');at=self.tick(c)
            if c.execute('SELECT 1 FROM blocked_certificates WHERE certificate=?',(scope['certificateSHA256'],)).fetchone():raise ValueError('Certificate permanently blocked')
            if c.execute('SELECT 1 FROM enrollments WHERE certificate=? AND epoch=?',(scope['certificateSHA256'],scope['epoch'])).fetchone():raise ValueError('Writer epoch already enrolled; no reactivation')
            if c.execute('SELECT count(*) FROM enrollments').fetchone()[0]>=100:raise ValueError('Authority enrollment limit reached')
            identity=str(uuid.uuid4());c.execute('INSERT INTO enrollments VALUES(?,?,?,?,?,?,?)',(identity,scope['certificateSHA256'],scope['epoch'],encode(scope),digest(scope),at,at+valid_for_ms));c.commit();return identity
    def authorize_scope(self,scope):
        validate_scope(scope)
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');at=self.tick(c)
            row=c.execute('SELECT id,scope,digest,issued_ms,expires_ms FROM enrollments WHERE certificate=? AND epoch=?',(scope['certificateSHA256'],scope['epoch'])).fetchone()
            if row and (not isinstance(row[0],str) or str(uuid.UUID(row[0]))!=row[0] or type(row[3]) is not int or type(row[4]) is not int or row[3]<0 or not 1<=row[4]-row[3]<=3600000):raise ValueError('Malformed enrollment lifetime/identity')
            if row and at>=row[4]:
                c.execute('INSERT OR IGNORE INTO revocations VALUES(?,?,?)',(row[0],'ENROLLMENT_EXPIRED',at));c.commit();raise ValueError('Enrollment expired permanently')
            if not row or row[1]!=encode(scope) or row[2]!=digest(scope) or not row[3]<=at<row[4]:raise ValueError('Writer not enrolled or scope changed')
            if c.execute('SELECT 1 FROM revocations WHERE enrollment=?',(row[0],)).fetchone() or c.execute('SELECT 1 FROM blocked_certificates WHERE certificate=?',(scope['certificateSHA256'],)).fetchone():raise ValueError('Writer revoked')
            c.commit()
            after=milliseconds(now())
            if after>=row[4]:
                self.revoke(row[0],'ENROLLMENT_EXPIRED');raise ValueError('Enrollment expired during authority lookup')
            if after<at:raise ValueError('Authority clock regressed during lookup')
            return row[0]
    def is_active(self,enrollment_id,scope):
        try:return self.authorize_scope(scope)==enrollment_id
        except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):return False
    def revoke(self,enrollment_id,reason='OWNER_REVOKED'):
        if reason not in REASONS:raise ValueError('Invalid revocation reason')
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');at=self.tick(c,True)
            if not c.execute('SELECT 1 FROM enrollments WHERE id=?',(enrollment_id,)).fetchone():raise ValueError('Unknown writer enrollment')
            c.execute('INSERT OR IGNORE INTO revocations VALUES(?,?,?)',(enrollment_id,reason,at));c.commit()
    def revoke_certificate(self,certificate,reason='CERTIFICATE_COMPROMISED'):
        if not isinstance(certificate,str) or not re.fullmatch('[0-9a-f]{64}',certificate) or reason not in REASONS:raise ValueError('Invalid certificate revocation')
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE');at=self.tick(c,True)
            c.execute('INSERT OR IGNORE INTO blocked_certificates VALUES(?,?,?)',(certificate,reason,at));c.commit()
