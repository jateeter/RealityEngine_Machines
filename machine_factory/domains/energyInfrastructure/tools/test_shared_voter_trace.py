import unittest
from run_shared_voter_control import TracedNativeMember

class ActualMemberSpy:
    epoch='scope.1';revision='a'*64;lease_ms=1000
    def __init__(self):self.calls=0;self.result={'simulationInvoked':False}
    def attempt_simulation(self):self.calls+=1;return self.result
    def deliver(self,*args):return self.attempt_simulation()

class TraceTests(unittest.TestCase):
    def test_trace_forwards_every_call_and_preserves_original_evidence(self):
        actual=ActualMemberSpy();trace=[];member=TracedNativeMember('cpp',actual,trace)
        member.deliver([],0,0,1000);actual.result['simulationInvoked']=True;member.attempt_simulation()
        self.assertEqual(actual.calls,2);self.assertFalse(trace[0]['result']['simulationInvoked'])
        self.assertTrue(trace[1]['result']['simulationInvoked']);self.assertEqual(member.epoch,actual.epoch)
    def test_member_failure_is_logged_and_propagated(self):
        actual=ActualMemberSpy();trace=[];member=TracedNativeMember('lsp',actual,trace)
        def fail():raise ValueError('member lost')
        actual.attempt_simulation=fail
        with self.assertRaises(ValueError):member.attempt_simulation()
        self.assertEqual({k:v for k,v in trace[0].items() if k!='durationMs'},
            {'sequence':1,'member':'lsp','method':'attempt_simulation','errorType':'ValueError'})
        self.assertGreaterEqual(trace[0]['durationMs'],0)

if __name__=='__main__':unittest.main()
