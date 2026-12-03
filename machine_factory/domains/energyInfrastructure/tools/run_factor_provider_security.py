#!/usr/bin/env python3
"""Actual isolated HTTPS factor-provider transport negatives; no AC40 admission claim."""
import argparse
from datetime import datetime,timezone
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import socket
import ssl
import tempfile
from run_integrated_accounting import provider_read
from run_sunspec_peer_probe import ROOT,module,environment,context,pin


def run(ci,localai):
    pki=module('factor_security_pki',ci/'scripts/lib/re_pki.py');tls=module('factor_security_tls',localai/'services/api/core/lane_tls.py')
    with tempfile.TemporaryDirectory(prefix='ei-factor-transport-') as td,environment({'RE_PKI_DIR':str(Path(td)/'pki')}):
        pki.init()
        for name,role,ips,dns in [('server','server',['127.0.0.1'],[]),('consumer','client',[],[]),('other','client',[],[]),('wrong-name','server',[],['wrong.invalid'])]:pki.issue(name,role,dns,ips,None)
        sm,cm,om,wm=[pki.paths(n) for n in ['server','consumer','other','wrong-name']]
        server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert']);payload={'kind':'TEST_ONLY_FACTOR_TRANSPORT_READ'}
        received,trace,digest=provider_read(payload,server,client,sp,cp)
        if received!=payload or not trace.get('server') or not trace.get('client'):raise ValueError('Authenticated provider read failed')
        negatives={}
        def expect(label,ctx=client,pinned=sp,server_ctx=server,action=None):
            try:provider_read(payload,server_ctx,ctx,pinned,cp,action)
            except (OSError,ValueError,HTTPException) as error:negatives[label]={'result':'REFUSED','error':type(error).__name__}
            else:raise ValueError('Unsafe factor transport accepted: '+label)
        expect('wrong-server-pin',pinned='0'*64)
        expect('unauthorized-client',ctx=context(tls,om))
        expect('wrong-server-name',server_ctx=context(tls,wm,True),pinned=pin(wm['cert']))
        missing=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);tls._apply_profile(missing);missing.load_verify_locations(cafile=cm['ca'])
        expect('missing-client-certificate',ctx=missing)
        old=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);old.minimum_version=old.maximum_version=ssl.TLSVersion.TLSv1_2;old.load_verify_locations(cafile=cm['ca']);old.load_cert_chain(cm['cert'],cm['key'])
        expect('tls12',ctx=old)
        suite=context(tls,cm);suite.set_ciphersuites('TLS_AES_128_GCM_SHA256');expect('nonprofile-suite',ctx=suite)
        def plaintext(port):
            with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                raw.sendall(b'GET /factors HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n');reply=raw.recv(1)
                if not reply:raise ConnectionError('TLS endpoint closed plaintext')
                return reply
        expect('plaintext',action=plaintext)
        with environment({'RE_PKI_DIR':str(Path(td)/'other-pki')}):
            pki.init();pki.issue('untrusted','client',[],[],None);untrusted=pki.paths('untrusted');wrongca=context(tls,untrusted)
        expect('wrong-ca',ctx=wrongca)
        pki.revoke('consumer');expect('revoked-client',server_ctx=context(tls,sm,True))
        pki.issue('consumer2','client',[],[],None);recovery=pki.paths('consumer2')
        after,_,_=provider_read(payload,context(tls,sm,True),context(tls,recovery),sp,pin(recovery['cert']))
        if after!=payload:raise ValueError('Post-negative authenticated provider read failed')
        return {'kind':'TEST_ONLY_FACTOR_PROVIDER_TRANSPORT','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','profileId':'re-transport-2026.11','positiveTransport':trace,'bodySHA256':digest,'negativeProbes':negatives,'postNegativeAuthenticatedRead':True,'sourcePins':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'tools/run_integrated_accounting.py',ci/'scripts/lib/re_pki.py',ci/'config/transport-profile.json',localai/'services/api/core/lane_tls.py']},'controlAction':'DENY','fullAcceptanceCasesRun':0,'limitations':['Isolated test conduit only, not all-conduit commissioning','Startup CRL checks, not live-session rotation','Known runtime advisories remain open; profile handshake behavior is not vulnerability clearance']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
