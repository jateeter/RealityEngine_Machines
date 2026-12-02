"""Explicit TEST_ONLY adversarial peer for the owner's listener; never a production client."""
import argparse
import json
from pathlib import Path
import socket
import ssl
import struct

p=argparse.ArgumentParser();p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--mode',choices=['unauthorized','missing-client','tls12','nonprofile-suite','plaintext'],required=True);p.add_argument('--other-material',type=Path,required=True);p.add_argument('config',type=Path);a=p.parse_args()
c=json.loads(a.config.read_text());material=json.loads(a.other_material.read_text()) if a.mode=='unauthorized' else c['material']
hello={'kind':'HELLO','worker':c['worker'],'token':c['token'],'epoch':c['epoch'],'revision':c['revision'],'leaseMs':c['leaseMs']}
body=json.dumps(hello).encode();wire=struct.pack('>I',len(body))+body
try:
    with socket.create_connection(('127.0.0.1',c['port']),timeout=3) as raw:
        if a.mode=='plaintext':raw.sendall(wire);raw.recv(4)
        else:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);ctx.load_verify_locations(cafile=material['ca']);ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2 if a.mode=='tls12' else ssl.TLSVersion.TLSv1_3
            if a.mode!='missing-client':ctx.load_cert_chain(material['cert'],material['key'])
            if a.mode=='nonprofile-suite':ctx.set_ciphersuites('TLS_AES_128_GCM_SHA256')
            with ctx.wrap_socket(raw,server_hostname='127.0.0.1') as stream:stream.sendall(wire);stream.recv(4)
except (OSError,ValueError):pass
