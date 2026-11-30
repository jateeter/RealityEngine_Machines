import json
from pathlib import Path
import socket
import ssl
import struct
import unittest
from sunspec_tls_peer import frame,request,response,receive,check_context
ROOT=Path(__file__).resolve().parents[1]
BLOCK=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
class ModbusSubsetTests(unittest.TestCase):
    def test_independent_wire_vector(self):
        self.assertEqual(request(0x1234).hex(),'12340000000601030000006b')
        reply=response(bytes.fromhex('12340000000601030000006b'),BLOCK)
        self.assertEqual(reply[:9].hex(),'1234000000d90103d6');self.assertEqual(reply[9:],BLOCK)
    def test_write_and_unsupported_functions_never_mutate(self):
        before=bytes(BLOCK)
        for function in [6,16,23,43,255]:
            with self.subTest(function=function):self.assertEqual(response(frame(1,bytes([function,0,0,0,1])),BLOCK)[7:],bytes([function|128,1]))
        self.assertEqual(BLOCK,before)
    def test_unsupported_windows(self):
        for start,count in [(1,107),(0,106),(0,0),(0,126),(65535,107)]:
            self.assertEqual(response(frame(1,struct.pack('>BHH',3,start,count)),BLOCK)[7:],bytes([131,2]))
        self.assertEqual(response(frame(1,b'\x03'),BLOCK)[7:],bytes([131,3]))
    def test_bad_headers_and_sizes(self):
        for wire in [b'',request()[:-1],request()+b'x',b'\0\0'+request()[2:],request()[:2]+b'\0\1'+request()[4:],request()[:6]+b'\x02'+request()[7:],b'x'*261]:
            with self.subTest(wire=wire[:7]),self.assertRaises(ValueError):response(wire,BLOCK)
        with self.assertRaises(ValueError):response(request(),b'x'*214)
    def test_transaction_bounds(self):
        for transaction in [0,65536,-1,True,'1']:
            with self.assertRaises(ValueError):request(transaction)
    def test_context_verification_cannot_be_disabled(self):
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with self.assertRaises(ValueError):check_context(context)
        context.minimum_version=context.maximum_version=ssl.TLSVersion.TLSv1_3;check_context(context)
    def test_fragmented_frame_and_truncation(self):
        class Fragmented:
            def __init__(self,data):self.data=data
            def recv(self,n):out=self.data[:min(n,1)];self.data=self.data[len(out):];return out
        self.assertEqual(receive(Fragmented(request(9))),(9,bytes.fromhex('030000006b')))
        with self.assertRaises(ValueError):receive(Fragmented(request()[:-1]))

class ClientResponseTests(unittest.TestCase):
    def test_response_identity_and_bounds(self):
        import hashlib
        from unittest.mock import patch
        from sunspec_tls_peer import read_block
        class Wire:
            def __init__(self,data):self.data=data
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def recv(self,n):out=self.data[:n];self.data=self.data[n:];return out
            def sendall(self,data):self.sent=data
            def getpeercert(self,**kwargs):return b'test-only-cert'
            def version(self):return 'TLSv1.3'
            def cipher(self):return ('TLS_AES_256_GCM_SHA384','TLSv1.3',256)
            def group(self):return 'X25519MLKEM768'
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);context.minimum_version=context.maximum_version=ssl.TLSVersion.TLSv1_3
        pinned=hashlib.sha256(b'test-only-cert').hexdigest();good=response(request(),BLOCK)
        for wire in [frame(2,good[7:]),frame(1,bytes([131,2])),frame(1,bytes([3,212])+BLOCK[:-2]),good[:6]+b'\x02'+good[7:],good[:-1],frame(1,bytes([3,214])+b'\0'*214)]:
            with self.subTest(header=wire[:9]),patch('socket.create_connection',return_value=Wire(b'')),patch.object(ssl.SSLContext,'wrap_socket',return_value=Wire(wire)),self.assertRaises(ValueError):read_block(9000,context,pinned)
        with patch('socket.create_connection',return_value=Wire(b'')),patch.object(ssl.SSLContext,'wrap_socket',return_value=Wire(good)):
            self.assertEqual(read_block(9000,context,pinned)['blockHex'],BLOCK.hex())
    def test_peer_pin_and_transport_fail_closed(self):
        from sunspec_tls_peer import check_peer
        from unittest.mock import Mock
        import hashlib
        peer=Mock();peer.getpeercert.return_value=b'test-cert';peer.version.return_value='TLSv1.3';peer.cipher.return_value=('TLS_AES_256_GCM_SHA384','TLSv1.3',256);peer.group.return_value='X25519MLKEM768'
        pin=hashlib.sha256(b'test-cert').hexdigest();check_peer(peer,pin)
        for field,value in [('version','TLSv1.2'),('cipher',('TLS_AES_128_GCM_SHA256','TLSv1.3',128)),('group','unknown')]:
            method=getattr(peer,field);before=method.return_value;method.return_value=value
            with self.assertRaises(ValueError):check_peer(peer,pin)
            method.return_value=before
        for value in ['0'*64,'invalid',None]:
            with self.assertRaises(ValueError):check_peer(peer,value)
