import unittest
from copy import deepcopy
from joint_authority_faults import validate_joint_authority
from shared_control_failures import AUTHORITY_CASES
from test_tls_native_worker import RESULT
class JointAuthorityTests(unittest.TestCase):
    def fixture(self):
        case=AUTHORITY_CASES[0]
        outcome={'qualification':{'delivery':{'nativeResult':{'simulationCallbacks':2}}},'fanoutRevoked':False,'durableOwnerActive':True,'adapterCalls':0,'intent':'PENDING'}
        result={**RESULT,'simulationInvoked':False,'ingested':False,'simulationCallbacks':2,'reason':'SOURCE_OR_LEASE_INVALID'}
        trace=[{'nativeScopeSequence':1,'member':m,'method':'attempt_simulation','result':dict(result)} for m in ('cpp','lsp','scala','rust','go')]
        audit={case:[{'result':'AGREES','followersVote':False,'followerResults':{'rust':dict(result),'go':dict(result)}}]}
        return {'cases':{case:outcome}},trace,audit
    def test_all_five_actual_denials_required(self):
        report,trace,audit=self.fixture();self.assertFalse(validate_joint_authority(report,trace,audit)['followersVote'])
        for mutation in [lambda t:t.pop(),lambda t:t[-1]['result'].update(simulationInvoked=True),lambda t:t[-2]['result'].update(simulationCallbacks=3),lambda t:t[-1].update(member='cpp')]:
            changed=deepcopy(trace);mutation(changed)
            with self.assertRaises(ValueError):validate_joint_authority(report,changed,audit)
    def test_revocation_dispatch_or_follower_promotion_cannot_be_labeled_expiry(self):
        report,trace,audit=self.fixture();case=AUTHORITY_CASES[0]
        for key,value in [('fanoutRevoked',True),('durableOwnerActive',False),('adapterCalls',1),('intent','ACKNOWLEDGED')]:
            changed=deepcopy(report);changed['cases'][case][key]=value
            with self.assertRaises(ValueError):validate_joint_authority(changed,trace,audit)
        audit[case][-1]['followersVote']=True
        with self.assertRaises(ValueError):validate_joint_authority(report,trace,audit)
if __name__=='__main__':unittest.main()
