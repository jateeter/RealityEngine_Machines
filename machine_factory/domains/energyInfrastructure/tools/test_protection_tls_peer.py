import json
import struct
import unittest
from unittest.mock import patch
import protection_tls_peer as peer


class Wire:
    def __init__(self, data): self.data = data; self.sent = b''
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def recv(self, count):
        block = self.data[:min(count, 1)]; self.data = self.data[len(block):]; return block
    def sendall(self, data): self.sent += data
    def settimeout(self, value): pass


class ProtectionWireTests(unittest.TestCase):
    def fetch(self, data):
        wire = Wire(data)
        class Context:
            def wrap_socket(self, *args, **kwargs): return wire
        with patch.object(peer, 'check_context'), patch.object(peer, 'check_peer', return_value={'unitSpy':True}), patch.object(peer.socket, 'create_connection', return_value=Wire(b'')):
            result = peer.fetch(1234, Context(), 'a'*64)
        self.assertEqual(wire.sent, peer.REQUEST)
        return result

    def test_fragmented_bounded_frame(self):
        body = b'{"statement":{"testOnly":true},"signature":"abc"}'
        self.assertEqual(self.fetch(struct.pack('>I',len(body))+body)['evidence']['signature'], 'abc')

    def test_bad_size_truncation_and_duplicate_fields_refused(self):
        for data in [b'', struct.pack('>I',0), struct.pack('>I',16385), struct.pack('>I',5)+b'{}', struct.pack('>I',13)+b'{"x":1,"x":2}']:
            with self.subTest(data=data[:4]), self.assertRaises(ValueError): self.fetch(data)

    def test_exact_rejects_truncation(self):
        with self.assertRaises(ValueError): peer.exact(Wire(b'x'),2)

    def test_unsupported_read_does_not_call_producer(self):
        from unittest.mock import Mock
        producer = Mock()
        wire = Wire(b'WRITExxx\n')
        class Listener:
            def accept(self): return wire, None
        class Context:
            def wrap_socket(self,*args,**kwargs): return wire
        with patch.object(peer, 'check_context'), patch.object(peer, 'check_peer'), self.assertRaises(ValueError):
            peer.serve_once(Listener(),Context(),'a'*64,producer)
        producer.assert_not_called()
        self.assertEqual(wire.sent,b'')

    def test_oversized_server_response_refused(self):
        wire = Wire(peer.REQUEST)
        class Listener:
            def accept(self): return wire, None
        class Context:
            def wrap_socket(self,*args,**kwargs): return wire
        with patch.object(peer, 'check_context'), patch.object(peer, 'check_peer'), self.assertRaises(ValueError):
            peer.serve_once(Listener(),Context(),'a'*64,lambda: {'oversized':'x'*17000})
        self.assertEqual(wire.sent,b'')
