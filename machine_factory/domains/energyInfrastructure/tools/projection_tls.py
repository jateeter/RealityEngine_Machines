"""Explicit certificate-pinned mTLS projection; no stdin or plaintext fallback."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import socket
import ssl
import stat
import struct
import subprocess
import tempfile
import time
from sunspec_tls_peer import exact

ROOT=Path(__file__).resolve().parents[1]
ENV='RE_ENERGY_PROJECTION_CHANNEL'

def program_pins():
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['tools/projection_worker.mjs','tools/project_bedes_electrical.mjs','tools/validate_function_bindings.mjs']}

def _private_json(path,limit=16384):
    path=Path(path)
    if path.parent.is_symlink():raise ValueError('Projection channel directory cannot be symlink')
    parent=path.parent.stat()
    if parent.st_uid!=os.getuid() or parent.st_mode&0o077:raise ValueError('Projection channel requires private owner directory')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        s=os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>limit:raise ValueError('Unsafe projection channel file')
        body=stream.read(limit+1)
    if len(body)>limit:raise ValueError('Projection channel bound exceeded')
    return json.loads(body)

def profile_check(p):
    t=p['tls'];s=t['cipherSuites'];g=t['keyExchangeGroups']['preferred']+t['keyExchangeGroups']['fallback']
    if t['versions']!=['TLSv1.3'] or not s or not set(s)<={'TLS_AES_256_GCM_SHA384','TLS_CHACHA20_POLY1305_SHA256'} or not g or not set(g)<={'X25519MLKEM768','X25519','secp384r1'}:raise ValueError('Unsupported projection TLS profile')

def channel():
    name=os.environ.get(ENV)
    if not name:raise ValueError('Explicit mTLS projection channel required; no plaintext fallback')
    c=_private_json(name);profile_check(c['profile'])
    if hashlib.sha256(json.dumps(c['profile'],sort_keys=True,separators=(',',':')).encode()).hexdigest()!=c['profileSHA256']:raise ValueError('Projection profile digest mismatch')
    if c.get('programPins')!=program_pins():raise ValueError('Projection program source drift')
    if type(c['port']) is not int or not 1<=c['port']<=65535:raise ValueError('Invalid loopback projection port')
    return c

def scope():
    c=channel()
    return {**{k:c[k] for k in ['serverPin','clientPin','profileSHA256']},'programPinsSHA256':hashlib.sha256(json.dumps(c['programPins'],sort_keys=True).encode()).hexdigest()}

def client_context(c):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_3
    if not hasattr(ctx,'set_ciphersuites') or not hasattr(ctx,'set_groups'):raise ValueError('Projection TLS needs Python 3.15+ profile controls')
    ctx.set_ciphersuites(':'.join(c['profile']['tls']['cipherSuites']))
    groups=c['profile']['tls']['keyExchangeGroups'];ctx.set_groups(':'.join(groups['preferred']+groups['fallback']))
    m=c['client'];ctx.load_verify_locations(cafile=m['ca']);ctx.load_cert_chain(m['cert'],m['key'])
    if m.get('crl'):ctx.load_verify_locations(cafile=m['crl']);ctx.verify_flags|=ssl.VERIFY_CRL_CHECK_LEAF
    return ctx

def peer(sock,c):
    t=c['profile']['tls'];actual=hashlib.sha256(sock.getpeercert(binary_form=True)).hexdigest()
    groups=t['keyExchangeGroups']['preferred']+t['keyExchangeGroups']['fallback']
    if actual!=c['serverPin'] or sock.version()!='TLSv1.3' or sock.cipher()[0] not in t['cipherSuites'] or sock.group() not in groups:raise ValueError('Projection TLS peer/profile mismatch')
    return {'version':sock.version(),'cipher':sock.cipher()[0],'group':sock.group(),'mtls':True,'serverCertificateSHA256':actual}

def project(reading):
    c=channel();body=json.dumps(reading,separators=(',',':')).encode()
    if len(body)>65536:raise ValueError('Projection request too large')
    with socket.create_connection(('127.0.0.1',c['port']),timeout=4) as raw:
        with client_context(c).wrap_socket(raw,server_hostname='127.0.0.1') as sock:
            peer(sock,c);sock.sendall(struct.pack('>I',len(body))+body)
            length=struct.unpack('>I',exact(sock,4))[0]
            if not 2<=length<=65536:raise ValueError('Invalid projection response bound')
            result=json.loads(exact(sock,length))
    if set(result)!={'ok','projection'} or result['ok'] is not True:raise ValueError('TLS projection refused')
    return result['projection']

@contextmanager
def session(server,client,profile):
    profile_check(profile)
    with tempfile.TemporaryDirectory(prefix='energy-projection-tls-') as td:
        root=Path(td);ready=root/'ready.json';worker=root/'worker.json';client_file=root/'client.json'
        pin=lambda p:hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(p).read_text())).hexdigest()
        cfg={'server':{k:str(v) if v is not None else None for k,v in server.items()},'clientPin':pin(client['cert']),'profile':profile,'ready':str(ready)}
        worker.write_text(json.dumps(cfg));worker.chmod(0o600)
        programs=program_pins()
        process=subprocess.Popen(['node',str(ROOT/'tools/projection_worker.mjs'),str(worker)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        previous=os.environ.get(ENV)
        try:
            deadline=time.monotonic()+8
            while not ready.exists():
                if process.poll() is not None or time.monotonic()>=deadline:raise ValueError('Projection TLS worker failed to start')
                time.sleep(.02)
            if programs!=program_pins():raise ValueError('Projection program changed at startup')
            port=_private_json(ready)['port']
            c={'programPins':programs,'port':port,'serverPin':pin(server['cert']),'clientPin':pin(client['cert']),'client':{k:str(v) if v is not None else None for k,v in client.items()},'profile':profile,'profileSHA256':hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
            client_file.write_text(json.dumps(c));client_file.chmod(0o600);os.environ[ENV]=str(client_file)
            with socket.create_connection(('127.0.0.1',port),timeout=4) as raw:
                with client_context(c).wrap_socket(raw,server_hostname='127.0.0.1') as sock:transport=peer(sock,c)
            yield {'config':c,'transport':transport,'process':process}
        finally:
            if previous is None:os.environ.pop(ENV,None)
            else:os.environ[ENV]=previous
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
