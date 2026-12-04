import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from shared_follower_faults import inject,FOLLOWER_CASES,validate_audits
from run_native_protection_peer import run
from test_tls_native_worker import RESULT
class FollowerFaultTests(unittest.TestCase):
    def test_real_held_mutation_is_marked_unsigned_and_uses_native_result(self):
        member=Mock();member.deliver.return_value={**RESULT,'simulationInvoked':False,'reason':'CURRENT_FRAME_NOT_ELIGIBLE'}
        core=SimpleNamespace(_followers={'go':member})
        result=inject(FOLLOWER_CASES[1],core)
        self.assertFalse(result['signedObservation']);member.deliver.assert_called_once();self.assertEqual(len(member.deliver.call_args.args[0]),32)
        member.deliver.return_value=RESULT
        with self.assertRaises(ValueError):inject(FOLLOWER_CASES[1],core)
    def test_unknown_fault_and_implicit_isolated_scope_modes_refused(self):
        with self.assertRaises(ValueError):inject('invented',None)
        with self.assertRaises(ValueError):run(None,None,None,isolated_native_scopes=True)
    def test_incomplete_or_promoted_role_audits_rejected(self):
        with self.assertRaises(ValueError):validate_audits({'cases':{'healthy':{}}},{})
        with self.assertRaises(ValueError):validate_audits({'cases':{'healthy':{}}},{'healthy':[]})
        event={'voters':['cpp','lsp','scala'],'followers':['rust','go'],'followersVote':True}
        with self.assertRaises(ValueError):validate_audits({'cases':{'healthy':{}}},{'healthy':[event]*5})
if __name__=='__main__':unittest.main()
