#!/usr/bin/env python3
"""Run literal-wire EI05 meter option oracles over actual isolated pinned mTLS."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import struct
import subprocess
import tempfile
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair
from sunspec_tls_peer import check_peer, receive


def run(ci, localai):
    profile = json.loads((ROOT/'assets/ei05-meter-peer-profile.json').read_text())
    for path, expected in profile['sourcePins'].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != expected:
            raise ValueError('Frozen profile source changed: '+path)
    pki = module('ei05_pki', ci/'scripts/lib/re_pki.py')
    tls = module('ei05_tls', localai/'services/api/core/lane_tls.py')
    block = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    # Literal MBAP/PDU oracles intentionally do not call the implementation frame builder.
    vectors = [('read', bytes.fromhex('12340000000601030000006b'), bytes([3,214])+block)]
    for function in [6,16,23,43,255]:
        vectors.append(('function-'+str(function), bytes.fromhex('12340000000601')+bytes([function,0,0,0,1]), bytes([function|128,1])))
    for start,count in [(1,107),(0,106),(0,0),(0,126),(65535,107)]:
        vectors.append((f'window-{start}-{count}', bytes.fromhex('1234000000060103')+struct.pack('>HH',start,count), bytes([131,2])))
    vectors.append(('malformed-read',bytes.fromhex('1234000000020103'),bytes([131,3])))
    for label,wire in [('wrong-unit','12340000000602030000006b'),('wrong-protocol','12340001000601030000006b'),('zero-transaction','00000000000601030000006b'),('invalid-length','1234000000010103')]:
        vectors.append((label,bytes.fromhex(wire),None))
    outcomes = []
    with tempfile.TemporaryDirectory(prefix='ei05-meter-options-') as td, environment({'RE_PKI_DIR':td}):
        pki.init(); pki.issue('server','server',[],['127.0.0.1'],None); pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client')
        server,client=context(tls,sm,True),context(tls,cm); sp,cp=pin(sm['cert']),pin(cm['cert'])
        for label,wire,expected in vectors:
            transports=[]
            def exchange(port):
                with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                    with client.wrap_socket(raw,server_hostname='127.0.0.1') as sock:
                        transports.append(check_peer(sock,sp));sock.sendall(wire)
                        return receive(sock)
            result,served,error,server_error=pair(server,client,sp,cp,block,exchange)
            if expected is None:
                passed = result is None and error is not None and server_error == 'ValueError' and len(transports)==1
            else:
                passed = not error and not server_error and result==(0x1234,expected) and served['writeApplied'] is False and served['readServed']==(label=='read')
            outcomes.append({'id':label,'result':'PASS' if passed else 'FAIL','requestHex':wire.hex(),'expectedPduHex':None if expected is None else expected.hex(),'actualPduHex':None if result is None else result[1].hex(),'clientError':error,'serverError':server_error,'transport':transports})
        # Read again after every write/invalid request: independently verify no effect.
        result,served,error,se=pair(server,client,sp,cp,block)
        unchanged=not error and not se and result['blockHex']==block.hex() and served['writeApplied'] is False
    return {'kind':'EI05_ACTUAL_MTLS_OPTION_MATRIX_NOT_FULL_AC06','result':'PASS' if unchanged and all(x['result']=='PASS' for x in outcomes) else 'FAIL','at':datetime.now(timezone.utc).isoformat(),'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'profileSHA256':hashlib.sha256((ROOT/'assets/ei05-meter-peer-profile.json').read_bytes()).hexdigest(),'externalPins':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ci/'scripts/lib/re_pki.py',ci/'config/transport-profile.json',localai/'services/api/core/lane_tls.py']},'options':outcomes,'postProbeReadUnchanged':unchanged,'simulatedHardware':True,'fullAcceptanceCasesRun':0,'controlAction':'DENY','limitations':['Single project peer pair, not vendor interoperability','No dynamic device clock, quality or calibration acquisition','Full dependency SBOM and independent profile review pending']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',required=True,action='store_true');p.add_argument('--ci-root',required=True,type=Path);p.add_argument('--localai-root',required=True,type=Path);a=p.parse_args()
    report=run(a.ci_root.resolve(),a.localai_root.resolve());print(json.dumps(report,indent=2));raise SystemExit(0 if report['result']=='PASS' else 1)
