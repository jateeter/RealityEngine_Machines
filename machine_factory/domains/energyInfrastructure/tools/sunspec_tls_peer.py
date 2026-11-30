"""Read-only TEST_ONLY SunSpec 203 window over mutually authenticated TLS 1.3.

Project subset: zero-based address 0, 107 registers, unit 1, function 03.
No discovery, writes, production deployment or Modbus Security conformance claim.
"""
import hashlib
import re
import socket
import ssl
import struct

SUITES={'TLS_AES_256_GCM_SHA384','TLS_CHACHA20_POLY1305_SHA256'}
REGISTERS=107

def exact(sock,count):
    chunks=[]
    while count:
        chunk=sock.recv(count)
        if not chunk:raise ValueError('Truncated Modbus ADU')
        chunks.append(chunk);count-=len(chunk)
    return b''.join(chunks)

def frame(transaction,pdu):
    if type(transaction) is not int or not 1<=transaction<=65535 or not 1<=len(pdu)<=253:raise ValueError('Unsupported Modbus frame')
    return struct.pack('>HHHB',transaction,0,len(pdu)+1,1)+pdu

def receive(sock):
    transaction,protocol,length,unit=struct.unpack('>HHHB',exact(sock,7))
    if not transaction or protocol!=0 or unit!=1 or not 2<=length<=254:raise ValueError('Unsupported MBAP header')
    return transaction,exact(sock,length-1)

def request(transaction=1):return frame(transaction,struct.pack('>BHH',3,0,REGISTERS))

def response(adu,block):
    """Pure bounded request oracle. Return exceptions without exposing any write path."""
    if len(block)!=REGISTERS*2 or block[:4]!=struct.pack('>HH',203,105):raise ValueError('Unsupported register image')
    if len(adu)<8 or len(adu)>260:raise ValueError('Invalid request ADU size')
    transaction,protocol,length,unit=struct.unpack('>HHHB',adu[:7]);pdu=adu[7:]
    if protocol!=0 or unit!=1 or not transaction or length!=len(pdu)+1:raise ValueError('Invalid request MBAP header')
    function=pdu[0]
    if function!=3:return frame(transaction,bytes([function|128,1]))
    if len(pdu)!=5:return frame(transaction,bytes([131,3]))
    start,count=struct.unpack('>HH',pdu[1:])
    if start!=0 or count!=REGISTERS:return frame(transaction,bytes([131,2]))
    return frame(transaction,bytes([3,len(block)])+block)

def check_context(context,server=False):
    if context.minimum_version!=ssl.TLSVersion.TLSv1_3 or context.maximum_version!=ssl.TLSVersion.TLSv1_3 or context.verify_mode!=ssl.CERT_REQUIRED or (not server and not context.check_hostname):raise ValueError('TLS context outside required verification profile')

def check_peer(sock,pin):
    if not isinstance(pin,str) or not re.fullmatch('[0-9a-f]{64}',pin):raise ValueError('Expected certificate SHA256 pin')
    actual=hashlib.sha256(sock.getpeercert(binary_form=True)).hexdigest()
    if sock.version()!='TLSv1.3' or sock.cipher()[0] not in SUITES or actual!=pin:raise ValueError('TLS version, cipher or peer identity mismatch')
    group=sock.group()
    if group not in {'X25519MLKEM768','X25519','secp384r1'}:raise ValueError('TLS key exchange outside profile')
    return {'tlsVersion':sock.version(),'cipher':sock.cipher()[0],'group':group,'peerCertificateSHA256':actual}

def read_block(port,context,server_pin,transaction=1):
    check_context(context)
    if type(port) is not int or not 1<=port<=65535:raise ValueError('Expected explicit loopback port')
    wire=request(transaction)
    with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
        with context.wrap_socket(raw,server_hostname='127.0.0.1') as sock:
            peer=check_peer(sock,server_pin);sock.sendall(wire);received,pdu=receive(sock)
            if received!=transaction or len(pdu)!=216 or pdu[:2]!=bytes([3,214]):raise ValueError('Modbus exception or mismatched response')
            block=pdu[2:]
            if block[:4]!=struct.pack('>HH',203,105):raise ValueError('Wrong SunSpec model header')
            return {'blockHex':block.hex(),'transport':peer,'transactionId':transaction,'unitId':1,'startAddress':0,'registerCount':REGISTERS,'simulationOnly':True,'controlAction':'DENY'}

def serve_once(listener,context,client_pin,block):
    """One bounded connection; caller owns listener and lifetime. No retry or mutation."""
    check_context(context,server=True)
    with listener.accept()[0] as raw:
        raw.settimeout(3)
        with context.wrap_socket(raw,server_side=True) as sock:
            peer=check_peer(sock,client_pin);transaction,pdu=receive(sock)
            reply=response(frame(transaction,pdu),block);sock.sendall(reply)
            return {'transport':peer,'transactionId':transaction,'function':pdu[0],'readServed':reply[7]==3,'writeApplied':False}
