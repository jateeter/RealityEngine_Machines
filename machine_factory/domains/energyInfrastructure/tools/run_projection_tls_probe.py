#!/usr/bin/env python3
"""Explicit TEST_ONLY projection link: actual TLS and negative security probes."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import tempfile
from projection_tls import session,project,ENV,client_context,peer
from run_sunspec_peer_probe import module,environment,ROOT

def run(ci_root):
    pki=module('energy_projection_pki',ci_root/'scripts/lib/re_pki.py')
    profile=json.loads((ci_root/'config/transport-profile.json').read_text())
    reading=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())
    with tempfile.TemporaryDirectory(prefix='energy-projection-probe-') as td,environment({'RE_PKI_DIR':str(Path(td)/'pki')}):
        pki.init()
        for name,role,ips in [('worker','server',['127.0.0.1']),('collector','client',[]),('other','client',[])]:pki.issue(name,role,[],ips,None)
        sm,cm,om=pki.paths('worker'),pki.paths('collector'),pki.paths('other');negative={}
        with session(sm,cm,profile) as active:
            values=project(reading)
            if [o['value'] for o in values['observations']]!=['12.5','230','400','60']:raise ValueError('TLS projector numerical mismatch')
            cfg=active['config'];transport=active['transport'];original=os.environ[ENV]
            def refused(name,action):
                try:action()
                except (OSError,ValueError):negative[name]='REFUSED'
                else:raise ValueError(name+' unexpectedly accepted')
            def altered(**fields):
                path=Path(td)/'altered.json';path.write_text(json.dumps({**cfg,**fields}));path.chmod(0o600)
                with environment({ENV:str(path)}):return project(reading)
            refused('wrong-server-pin',lambda:altered(serverPin='0'*64))
            refused('unapproved-client',lambda:altered(client={k:str(v) if v is not None else None for k,v in om.items()}))
            def raw(ctx,wire):
                with socket.create_connection(('127.0.0.1',cfg['port']),timeout=3) as sock:
                    if ctx is None:sock.sendall(wire);return sock.recv(4)
                    with ctx.wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                        tls.sendall(wire);result=tls.recv(4)
                        if not result:raise ValueError('TLS request refused')
                        return result
            no_cert=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);no_cert.minimum_version=no_cert.maximum_version=ssl.TLSVersion.TLSv1_3;no_cert.load_verify_locations(cafile=cm['ca'])
            old=client_context(cfg);old.minimum_version=old.maximum_version=ssl.TLSVersion.TLSv1_2
            weak=client_context(cfg);weak.set_ciphersuites('TLS_AES_128_GCM_SHA256')
            body=json.dumps(reading,separators=(',',':')).encode();wire=struct.pack('>I',len(body))+body
            for name,ctx in [('missing-client-certificate',no_cert),('tls12',old),('nonprofile-suite',weak)]:refused(name,lambda ctx=ctx:raw(ctx,wire))
            def plaintext():
                result=raw(None,wire)
                if not result:raise ValueError('Plaintext refused')
                if result[0] in (20,21,22,23):raise ValueError('TLS record, not plaintext application response')
                raise AssertionError('Plaintext returned application bytes')
            refused('plaintext',plaintext)
            refused('oversized-request',lambda:project({'oversized':'x'*65537}))
            refused('oversized-frame',lambda:raw(client_context(cfg),struct.pack('>I',65537)))
            active['process'].terminate();active['process'].wait(timeout=5)
            refused('worker-loss',lambda:project(reading))
        pki.revoke('collector')
        try:
            with session(sm,cm,profile):project(reading)
        except (OSError,ValueError):negative['revoked-client']='REFUSED'
        else:raise ValueError('Revoked projection client accepted')
        return {'result':'PASS','at':datetime.now(timezone.utc).isoformat(),'kind':'TEST_ONLY_PROJECTION_TLS_PROBE','transport':transport,'negativeProbes':negative,'observations':[{'point':o['pointName'],'value':o['value'],'unit':o['unit']} for o in values['observations']],'controlAction':'DENY','behavioralCasesRun':0}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve()),indent=2))
