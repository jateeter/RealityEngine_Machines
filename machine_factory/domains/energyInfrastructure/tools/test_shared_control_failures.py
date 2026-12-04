import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
from shared_control_failures import AUTHORITY_CASES,inject_authority_failure,validate_authority_trace

class AuthorityFaultTests(unittest.TestCase):
    def test_revocation_uses_actual_validator_and_durable_owner_at_second_check(self):
        state={'active':True,'calls':0,'revokes':[]}
        def owner():state['calls']+=1;return state['active']
        def revoke(identity,reason):state['revokes'].append((identity,reason));state['active']=False
        worker=SimpleNamespace(_owner=owner)
        grant=SimpleNamespace(enrollment_id='enrollment',authority=SimpleNamespace(revoke=revoke),durable_active=lambda:state['active'])
        core=SimpleNamespace(_members={'lsp':SimpleNamespace(member=worker)})
        evidence=inject_authority_failure(AUTHORITY_CASES[1],core,grant)
        self.assertEqual(state['calls'],0);self.assertTrue(worker._owner());self.assertEqual(state['revokes'],[])
        self.assertFalse(worker._owner());self.assertEqual(state['revokes'],[('enrollment','OWNER_REVOKED')])
        self.assertEqual(state['calls'],2);self.assertTrue(evidence['firstOwnerCheckActive']);self.assertFalse(evidence['durableActiveAfterRevocation'])
        self.assertFalse(worker._owner());self.assertEqual(len(state['revokes']),1)
    def test_elapsed_fault_waits_past_actual_lease_without_changing_grant(self):
        grant=SimpleNamespace(lease_ms=1000)
        with patch('shared_control_failures.time.sleep') as sleep,patch('shared_control_failures.time.monotonic',side_effect=[10,11.05]):
            evidence=inject_authority_failure(AUTHORITY_CASES[0],None,grant)
        sleep.assert_called_once_with(1.05);self.assertGreaterEqual(evidence['elapsedMs'],1000)
    def fixtures(self):
        from test_tls_native_worker import RESULT
        report={'cases':{case:{'qualification':{'delivery':{'nativeResult':{'simulationCallbacks':2}}}} for case in AUTHORITY_CASES}}
        trace=[]
        for ordinal,case in enumerate(AUTHORITY_CASES,1):
            for member in ['cpp','lsp','scala']:
                partial=ordinal==2 and member=='cpp'
                result={**RESULT,'ingested':False,'simulationInvoked':partial,'simulationCallbacks':3 if partial else 2,
                        'reason':'LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION' if partial else 'OWNER_INVALID_AT_USE' if ordinal==2 else 'SOURCE_OR_LEASE_INVALID'}
                trace.append({'nativeScopeSequence':ordinal,'member':member,'method':'attempt_simulation','result':result})
        return report,trace
    def test_trace_requires_all_actual_member_results_and_exact_boundary(self):
        report,trace=self.fixtures();validate_authority_trace(report,trace)
        for mutate in [lambda t:t.pop(),lambda t:t[0]['result'].update(simulationInvoked=True),lambda t:t[4]['result'].update(simulationCallbacks=3),lambda t:t[3]['result'].update(simulationInvoked=False),lambda t:t[4].update(member='cpp')]:
            changed=deepcopy(trace);mutate(changed)
            with self.assertRaises(ValueError):validate_authority_trace(report,changed)
    def test_unsupported_case_refused(self):
        with self.assertRaises(ValueError):inject_authority_failure('invented',None,None)

if __name__=='__main__':unittest.main()
