#!/usr/bin/env python3
"""Explicit actual TLS/signature utility probe; no command, engine or admission."""
import argparse
import json
from pathlib import Path
import socket
import ssl
import time
from ac01_utility_source import UtilityRequestSource, statement
from run_sunspec_peer_probe import module, environment, context, pin
from simulator_evidence import sign
from utility_tls_peer import pair


def run(ci_root, localai_root, work):
    if work.exists():
        raise ValueError('New private work directory required; no reuse')
    work.mkdir(mode=0o700)
    pki=module('ac01_utility_probe_pki',ci_root/'scripts/lib/re_pki.py')
    tls=module('ac01_utility_probe_tls',localai_root/'services/api/core/lane_tls.py')
    with environment({'RE_PKI_DIR':str(work/'pki')}):
        pki.init()
        for name,role,ips in [('utility','server',['127.0.0.1']),('consumer','client',[]),('other','client',[])]:
            pki.issue(name,role,[],ips,None)
        sm,cm,om=[pki.paths(n) for n in ('utility','consumer','other')]
        server,client=context(tls,sm,True),context(tls,cm)
        sp,cp=pin(sm['cert']),pin(cm['cert'])
        source=UtilityRequestSource.create(work/'source',sp,'b'*64)
        body=statement('b'*64,'c'*64,'d'*64,0,int(time.time()*1000))
        calls=[]
        def producer():
            calls.append('served');return sign(body,sm['key'])
        read,served=pair(server,client,sp,cp,producer)
        receipt=source.consume(read['evidence'],Path(sm['cert']).read_text(),'c'*64,'d'*64,0,int(time.time()*1000))
        if not served['readServed'] or served['writeApplied'] or source.inspect()['nextStep']!=1:
            raise ValueError('Actual utility intake differs')
        outcomes={}
        for name,selected,pinned in [('wrong-server-pin',client,'0'*64),('unapproved-client',context(tls,om),sp)]:
            before=len(calls)
            try:pair(server,selected,pinned,cp,producer)
            except ValueError:outcomes[name]='REFUSED'
            else:raise ValueError(name+' accepted')
            if len(calls)!=before:raise ValueError('Refused client reached utility producer')
        no_cert=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);tls._apply_profile(no_cert);no_cert.load_verify_locations(cafile=cm['ca'])
        old=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);old.minimum_version=old.maximum_version=ssl.TLSVersion.TLSv1_2
        old.load_verify_locations(cafile=cm['ca']);old.load_cert_chain(cm['cert'],cm['key'])
        nonprofile=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);tls._apply_profile(nonprofile)
        nonprofile.set_ciphersuites('TLS_AES_128_GCM_SHA256');nonprofile.load_verify_locations(cafile=cm['ca']);nonprofile.load_cert_chain(cm['cert'],cm['key'])
        def handshake(ctx):
            def action(port):
                with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                    with ctx.wrap_socket(raw,server_hostname='127.0.0.1') as sock:
                        sock.sendall(b'AC01UTILITY1\n');return sock.recv(4)
            return action
        def plaintext(port):
            with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                raw.sendall(b'AC01UTILITY1\n');return raw.recv(4)
        for name,action in [('no-client-certificate',handshake(no_cert)),('tls12',handshake(old)),
                            ('nonprofile-suite',handshake(nonprofile)),('plaintext',plaintext)]:
            before=len(calls)
            try:pair(server,client,sp,cp,producer,action)
            except ValueError:outcomes[name]='REFUSED'
            else:raise ValueError(name+' accepted')
            if len(calls)!=before:raise ValueError('Refused transport reached utility producer')
        try:source.consume(read['evidence'],Path(sm['cert']).read_text(),'c'*64,'d'*64,0,int(time.time()*1000))
        except ValueError:outcomes['durable-replay']='REFUSED'
        else:raise ValueError('Utility replay accepted')
        pki.revoke('consumer')
        before=len(calls)
        try:pair(context(tls,sm,True),client,sp,cp,producer)
        except ValueError:outcomes['revoked-client']='REFUSED'
        else:raise ValueError('Revoked utility client accepted')
        if len(calls)!=before:raise ValueError('Revoked client reached utility producer')
        result={'result':'TEST_ONLY_UTILITY_INTAKE_PASS','transport':{'client':read['transport'],'server':served['transport']},
                'receipt':receipt,'refusals':outcomes,'producerCalls':len(calls),'adapterCalls':0,
                'completeCaseExecuted':False,'domainAdmission':False,'operationallyAuthorized':False,
                'limitations':['Project framing, not OASIS protocol conformance','No final operating Source/action join',
                               'Startup CRL enforcement only; no live-session revocation claim']}
        (work/'utility-probe-result.json').write_text(json.dumps(result,indent=2)+'\n')
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    for name in ['ci-root','localai-root','work-dir']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();result=run(args.ci_root,args.localai_root,args.work_dir)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
