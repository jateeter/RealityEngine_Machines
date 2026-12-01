#!/usr/bin/env python3
"""Explicit isolated TEST_ONLY peer probe: real TLS/MBAP bytes, synthetic hardware."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
from sunspec_tls_peer import read_block,serve_once,request,frame,receive,check_peer
ROOT=Path(__file__).resolve().parents[1]

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);out=importlib.util.module_from_spec(spec);spec.loader.exec_module(out);return out

@contextmanager
def environment(values):
    before={k:os.environ.get(k) for k in values};os.environ.update(values)
    try:yield
    finally:
        for k,v in before.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v

def pin(cert):return hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(cert).read_text())).hexdigest()

def context(tls,material,server=False):
    with environment({'RE_TLS_CERT':material['cert'],'RE_TLS_KEY':material['key'],'RE_TLS_CA':material['ca'],'RE_TLS_CRL':material['crl']}):
        tls.client_context.cache_clear()
        return tls.server_context() if server else tls.client_context()

def pair(server,client,server_pin,client_pin,block,action=None):
    with socket.socket() as listener,ThreadPoolExecutor(max_workers=1) as executor:
        listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(5)
        future=executor.submit(serve_once,listener,server,client_pin,block)
        try:
            result=(action or (lambda port:read_block(port,client,server_pin)))(listener.getsockname()[1]);error=None
        except (OSError,ValueError) as e:result=None;error=type(e).__name__
        try:served=future.result(timeout=6);server_error=None
        except (OSError,ValueError) as e:served=None;server_error=type(e).__name__
        return result,served,error,server_error

def run(ci_root,localai_root):
    pki=module('energy_probe_pki',ci_root/'scripts/lib/re_pki.py');tls=module('energy_probe_tls',localai_root/'services/api/core/lane_tls.py')
    fixture=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text());block=bytes.fromhex(fixture['blockHex'])
    with tempfile.TemporaryDirectory(prefix='energy-peer-test-only-') as tmp,environment({'RE_PKI_DIR':tmp}):
        pki.init()
        for name,kind,ips in [('server','server',['127.0.0.1']),('client','client',[]),('other-client','client',[])]:pki.issue(name,kind,[],ips,None)
        sm,cm,om=[pki.paths(n) for n in ['server','client','other-client']]
        server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
        result,served,error,server_error=pair(server,client,sp,cp,block)
        if error or server_error or result['blockHex']!=block.hex() or not served['readServed'] or served['writeApplied']:raise ValueError('Authenticated readback failed')
        outcomes={}
        for label,ctx,pinned in [('wrong-server-pin',client,'0'*64),('unapproved-client',context(tls,om),sp)]:
            r,s,e,se=pair(server,ctx,pinned,cp,block)
            if r is not None or not e:raise ValueError(label+' unexpectedly accepted')
            outcomes[label]='REFUSED'
        # Named negative transport fixtures retain chain/hostname verification.
        no_cert=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);tls._apply_profile(no_cert);no_cert.load_verify_locations(cafile=cm['ca'])
        old=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);old.minimum_version=old.maximum_version=ssl.TLSVersion.TLSv1_2;old.load_verify_locations(cafile=cm['ca']);old.load_cert_chain(cm['cert'],cm['key'])
        nonprofile=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);tls._apply_profile(nonprofile);nonprofile.set_ciphersuites('TLS_AES_128_GCM_SHA256');nonprofile.load_verify_locations(cafile=cm['ca']);nonprofile.load_cert_chain(cm['cert'],cm['key'])
        def handshake(ctx):
            def action(port):
                with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                    with ctx.wrap_socket(raw,server_hostname='127.0.0.1') as sock:sock.sendall(request());return receive(sock)
            return action
        for label,ctx in [('no-client-certificate',no_cert),('tls12',old),('nonprofile-suite',nonprofile)]:
            r,s,e,se=pair(server,client,sp,cp,block,handshake(ctx))
            if r is not None or not e:raise ValueError(label+' unexpectedly accepted')
            outcomes[label]='REFUSED'
        def plaintext(port):
            with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:raw.sendall(request());return receive(raw)
        r,s,e,se=pair(server,client,sp,cp,block,plaintext)
        if r is not None or not e:raise ValueError('Plaintext unexpectedly accepted')
        outcomes['plaintext']='REFUSED'
        def write(port):
            with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                with client.wrap_socket(raw,server_hostname='127.0.0.1') as sock:
                    check_peer(sock,sp);sock.sendall(frame(5,bytes.fromhex('0600000001')));return receive(sock)
        r,s,e,se=pair(server,client,sp,cp,block,write)
        if e or se or r!=(5,bytes([134,1])) or s['writeApplied'] or s['readServed']:raise ValueError('Write denial failed')
        outcomes['write-function']='REFUSED_ILLEGAL_FUNCTION'
        pki.revoke('client');revoked_server=context(tls,sm,True)
        r,s,e,se=pair(revoked_server,client,sp,cp,block)
        if r is not None or not e:raise ValueError('Revoked client unexpectedly accepted')
        outcomes['revoked-client']='REFUSED'
        fixture['blockHex']=result['blockHex']
        from projection_tls import session as projection_session,project
        pki.issue('projection-server','server',[],['127.0.0.1'],None);pki.issue('projection-client','client',[],[],None)
        profile=json.loads((ci_root/'config/transport-profile.json').read_text())
        with projection_session(pki.paths('projection-server'),pki.paths('projection-client'),profile) as projection:
            projected=project(fixture);projection_transport=projection['transport']
        return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_AUTHENTICATED_SUNSPEC_PEER_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','projectionTransport':projection_transport,'clientTransport':result['transport'],'serverTransport':served['transport'],'negativeProbes':outcomes,
            'readbackSHA256':hashlib.sha256(block).hexdigest(),'observations':[{'point':o['pointName'],'value':o['value'],'unit':o['unit']} for o in projected['observations']],
            'fixtureClock':True,'peerCertificateAuthenticated':True,'assetTruthQualified':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
