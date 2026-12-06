"""Isolated TEST_ONLY utility schedule read; bilateral pinned mTLS, no actuator API.

Project framing only: this is not an OASIS Energy Interoperation wire protocol.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import socket
import struct
from durable_storage import unique_object
from protection_tls_peer import exact, LIMIT
from simulator_evidence import encoded
from sunspec_tls_peer import check_context, check_peer

REQUEST = b'AC01UTILITY1\n'


def fetch(port, context, server_pin):
    check_context(context)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('Explicit loopback utility peer required')
    with socket.create_connection(('127.0.0.1', port), timeout=3) as raw:
        with context.wrap_socket(raw, server_hostname='127.0.0.1') as sock:
            transport = check_peer(sock, server_pin)
            sock.sendall(REQUEST)
            length = struct.unpack('>I', exact(sock, 4))[0]
            if not 1 <= length <= LIMIT:
                raise ValueError('Utility frame exceeds bound')
            evidence = json.loads(exact(sock, length), object_pairs_hook=unique_object)
    return {'evidence': evidence, 'transport': transport}


def serve_once(listener, context, client_pin, producer):
    check_context(context, server=True)
    with listener.accept()[0] as raw:
        raw.settimeout(3)
        with context.wrap_socket(raw, server_side=True) as sock:
            transport = check_peer(sock, client_pin)
            if exact(sock, len(REQUEST)) != REQUEST:
                raise ValueError('Unsupported utility read')
            body = encoded(producer())
            if not 1 <= len(body) <= LIMIT:
                raise ValueError('Utility response exceeds bound')
            sock.sendall(struct.pack('>I', len(body))+body)
    return {'transport': transport, 'readServed': True, 'writeApplied': False}


def pair(server, client, server_pin, client_pin, producer, action=None):
    with socket.socket() as listener, ThreadPoolExecutor(max_workers=1) as executor:
        listener.bind(('127.0.0.1', 0)); listener.listen(1); listener.settimeout(3)
        future = executor.submit(serve_once, listener, server, client_pin, producer)
        error = None
        try:
            result = (action or (lambda port: fetch(port, client, server_pin)))(listener.getsockname()[1])
        except (OSError, ValueError) as failure:
            error = failure; result = None
        try:
            served = future.result(timeout=5)
        except (OSError, ValueError) as failure:
            error = error or failure; served = None
        if error is not None:
            raise ValueError('Utility TLS exchange refused') from error
        return result, served
