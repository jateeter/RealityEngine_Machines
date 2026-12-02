"""Protocol boundary spies; real TLS/native evidence is the explicit live probe."""
import json
import struct
import threading
import unittest
from tls_native_worker import send, receive, TlsNativeWorker, canonical_group

RESULT={'ingested':True,'simulationInvoked':True,'reason':'LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION','simulationCallbacks':1,'nativePeCoreSourceRegistered':True,'acceptedDomainSourceActivationPerformed':False,'controlAction':'DENY','behavioralCasesRun':0}

def frame(value):
    body=json.dumps(value).encode();return struct.pack('>I',len(body))+body

class WireSpy:
    def __init__(self,messages=()):self.incoming=b''.join(frame(m) for m in messages);self.outgoing=[]
    def recv(self,n):body,self.incoming=self.incoming[:n],self.incoming[n:];return body
    def shutdown(self,*args):pass
    def close(self):pass
    def sendall(self,body):self.outgoing.append(json.loads(body[4:]))

class TlsNativeWorkerProtocolTests(unittest.TestCase):
    def core(self,messages,owner=lambda:True):
        core=TlsNativeWorker.__new__(TlsNativeWorker);core._lock=threading.RLock();core._closed=False;core._sequence=0;core._process=None;core._owner=owner;core._socket=WireSpy(messages);return core
    def result(self,**changes):return {'kind':'RESULT','id':1,'result':{**RESULT,**changes}}
    def check(self,n):return {'kind':'OWNER_CHECK','id':1,'check':n}
    def test_simulation_without_two_live_checks_refused(self):
        core=self.core([self.result()])
        with self.assertRaisesRegex(ValueError,'lacked live owner'):core._exchange('DELIVER')
        self.assertTrue(core._closed)
    def test_live_owner_checks_bound_to_command(self):
        calls=[];core=self.core([self.check(1),self.check(2),self.result()],lambda:calls.append(True) or True)
        self.assertTrue(core._exchange('DELIVER')['simulationInvoked']);self.assertEqual(len(calls),2)
        self.assertEqual([m['kind'] for m in core._socket.outgoing],['DELIVER','OWNER_VERDICT','OWNER_VERDICT'])
    def test_owner_denial_cannot_be_overridden_by_later_true_or_result(self):
        answers=iter([False,True]);core=self.core([self.check(1),self.check(2),self.result()],lambda:next(answers))
        with self.assertRaises(ValueError):core._exchange('DELIVER')
        self.assertFalse(core._socket.outgoing[1]['active'])
    def test_wrong_response_sequence_refused(self):
        core=self.core([{'kind':'OWNER_CHECK','id':2,'check':1}])
        with self.assertRaisesRegex(ValueError,'sequence'):core._exchange('ATTEMPT')
    def test_replayed_owner_check_refused(self):
        core=self.core([self.check(1),self.check(1)])
        with self.assertRaisesRegex(ValueError,'owner check'):core._exchange('DELIVER')
    def test_forged_operating_authority_refused(self):
        core=self.core([self.check(1),self.check(2),self.result(controlAction='ALLOW')])
        with self.assertRaises(ValueError):core._exchange('DELIVER')
    def test_owner_check_limit_enforced(self):
        core=self.core([self.check(n) for n in range(1,10)])
        with self.assertRaisesRegex(ValueError,'owner check'):core._exchange('DELIVER')
    def test_excess_frame_lengths_refused_before_body(self):
        wire=WireSpy();wire.incoming=struct.pack('>I',65537)
        with self.assertRaises(ValueError):receive(wire)
        with self.assertRaises(ValueError):send(WireSpy(),{'oversized':'x'*65537})

    def test_only_approved_group_case_aliases_are_accepted(self):
        profile={'tls':{'keyExchangeGroups':{'preferred':['X25519MLKEM768'],'fallback':['X25519','secp384r1']}}}
        self.assertEqual(canonical_group('x25519',profile),'X25519')
        self.assertEqual(canonical_group('X25519MLKEM768',profile),'X25519MLKEM768')
        for value in ['secp256r1','X448',None]:
            with self.assertRaises(ValueError):canonical_group(value,profile)
