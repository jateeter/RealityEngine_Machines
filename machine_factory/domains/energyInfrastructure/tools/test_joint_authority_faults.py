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
        owner=AUTHORITY_CASES[1]
        partial={**result,'simulationInvoked':True,'simulationCallbacks':3,'reason':'LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION'}
        denied={**result,'reason':'OWNER_INVALID_AT_USE'}
        trace.extend({'nativeScopeSequence':2,'member':m,'method':'attempt_simulation','result':dict(partial if m=='cpp' else denied)} for m in ('cpp','lsp','scala'))
        audit[owner]=[{'result':'REFUSED','followersVote':False,'voterDecision':None,'followerResults':{}}]
        owner_outcome={'qualification':outcome['qualification'],'fanoutRevoked':True,'durableOwnerActive':False,'adapterCalls':0,'intent':'PENDING','regrant':'REFUSED'}
        return {'cases':{case:outcome,owner:owner_outcome}},trace,audit
    def test_all_five_actual_denials_required(self):
        report,trace,audit=self.fixture();self.assertFalse(validate_joint_authority(report,trace,audit)['followersVote'])
        for mutation in [lambda t:t.pop(),lambda t:t[-1]['result'].update(simulationInvoked=True),lambda t:t[-2]['result'].update(simulationCallbacks=3),lambda t:t[-1].update(member='cpp')]:
            changed=deepcopy(trace);mutation(changed)
            with self.assertRaises(ValueError):validate_joint_authority(report,changed,audit)
    def test_partial_voters_cannot_be_repaired_by_follower_or_active_owner(self):
        report,trace,audit=self.fixture();case=AUTHORITY_CASES[1]
        changed=deepcopy(trace);changed.append({**changed[-1],'member':'rust'})
        with self.assertRaises(ValueError):validate_joint_authority(report,changed,audit)
        changed=deepcopy(audit);changed[case][-1]['followerResults']={'rust':dict(RESULT)}
        with self.assertRaises(ValueError):validate_joint_authority(report,trace,changed)
        report['cases'][case]['durableOwnerActive']=True
        with self.assertRaises(ValueError):validate_joint_authority(report,trace,audit)

    def test_revocation_dispatch_or_follower_promotion_cannot_be_labeled_expiry(self):
        report,trace,audit=self.fixture();case=AUTHORITY_CASES[0]
        for key,value in [('fanoutRevoked',True),('durableOwnerActive',False),('adapterCalls',1),('intent','ACKNOWLEDGED')]:
            changed=deepcopy(report);changed['cases'][case][key]=value
            with self.assertRaises(ValueError):validate_joint_authority(changed,trace,audit)
        audit[case][-1]['followersVote']=True
        with self.assertRaises(ValueError):validate_joint_authority(report,trace,audit)
if __name__=='__main__':unittest.main()
