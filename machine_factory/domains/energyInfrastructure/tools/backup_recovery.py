"""Explicit TEST_ONLY quarantined recovery; never imports backed-up grants or receipts."""
from contextlib import closing
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid
from authority_bootstrap import AuthorityBootstrap
from observation_inbox import ObservationInbox, encode, validate_config
from writer_authority import WriterAuthority

LIMIT = 4*1024*1024


def private_write(path, body):
    AuthorityBootstrap._directory(Path(path).parent)
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
    with os.fdopen(fd,'wb') as stream:
        stream.write(body); stream.flush(); os.fsync(stream.fileno())


def export_test_only(path, inbox, authority):
    """Owner must quiesce both stores first. This is not a live atomic backup service."""
    state = inbox.inspect()
    with closing(authority.connect()) as connection:
        authority.meta(connection)
    stores = {}
    for name, store in [('inbox',inbox),('authority',authority)]:
        # Refuse a non-quiescent rollback journal rather than archiving a partial transaction.
        if any(Path(str(store.path)+suffix).exists() for suffix in ['-journal','-wal','-shm']):
            raise ValueError('Backup requires quiescent stores')
        body = store.path.read_bytes()
        if not 1 <= len(body) <= LIMIT//4:
            raise ValueError('Backup database bound exceeded')
        stores[name] = {'sha256':hashlib.sha256(body).hexdigest(),'bytes':base64.b64encode(body).decode('ascii')}
    value = {'schemaVersion':'1.0.0','kind':'TEST_ONLY_QUARANTINED_BACKUP','inboxId':state['inboxId'],
             'authorityId':authority.authority_id,'configuration':inbox.config,'stores':stores}
    body = encode(value).encode()
    if len(body) > LIMIT:
        raise ValueError('Backup envelope bound exceeded')
    private_write(path,body)
    return hashlib.sha256(body).hexdigest()


def recover_test_only(snapshot, expected_sha256, destination, fresh_config):
    """Caller supplies an independently retained snapshot pin; archives never become active DBs."""
    if not isinstance(expected_sha256,str) or not re.fullmatch('[0-9a-f]{64}',expected_sha256):
        raise ValueError('Independent backup pin required')
    snapshot = Path(snapshot)
    AuthorityBootstrap._directory(snapshot.parent)
    fd = os.open(snapshot,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o400 or not 1 <= info.st_size <= LIMIT:
            raise ValueError('Unsafe backup file')
        body = stream.read(LIMIT+1)
    if len(body) > LIMIT:
        raise ValueError('Backup envelope bound exceeded')
    if hashlib.sha256(body).hexdigest() != expected_sha256:
        raise ValueError('Backup pin mismatch')
    value = json.loads(body)
    if set(value) != {'schemaVersion','kind','inboxId','authorityId','configuration','stores'} or value['schemaVersion'] != '1.0.0' or value['kind'] != 'TEST_ONLY_QUARANTINED_BACKUP':
        raise ValueError('Unsupported backup envelope')
    for name in ['inboxId','authorityId']:
        if str(uuid.UUID(value[name])) != value[name]:
            raise ValueError('Invalid backup identity')
    if set(value['stores']) != {'inbox','authority'}:
        raise ValueError('Backup stores missing')
    for item in value['stores'].values():
        if set(item) != {'sha256','bytes'}:
            raise ValueError('Invalid backup database envelope')
        raw = base64.b64decode(item['bytes'],validate=True)
        if not 1 <= len(raw) <= LIMIT//4 or hashlib.sha256(raw).hexdigest() != item['sha256']:
            raise ValueError('Backup database digest mismatch')
    validate_config(fresh_config)
    prior = value['configuration']
    if (fresh_config['simulatorEpoch'] is None or fresh_config['simulatorEpoch'] == prior['simulatorEpoch'] or
            fresh_config['serverCertificateSHA256'] == prior['serverCertificateSHA256']):
        raise ValueError('Recovery requires a fresh simulator epoch and meter certificate')
    destination = Path(destination)
    AuthorityBootstrap._directory(destination.parent)
    destination.mkdir(mode=0o700,exist_ok=False)
    # Evidence only: no backed-up SQLite image is opened or copied to an active database.
    private_write(destination/'quarantined-backup.json',body)
    inbox = ObservationInbox.create(destination/'inbox',fresh_config)
    authority = WriterAuthority.create_test_only(destination/'authority')
    authority.revoke_certificate(prior['serverCertificateSHA256'])
    bootstrap_path = destination/'bootstrap.json'
    bootstrap_pin = AuthorityBootstrap.provision_test_only(bootstrap_path,authority)
    return {'inbox':inbox,'authority':authority,'bootstrapPath':bootstrap_path,'bootstrapPin':bootstrap_pin}
