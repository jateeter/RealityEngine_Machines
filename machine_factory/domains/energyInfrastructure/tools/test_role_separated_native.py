import unittest
from copy import deepcopy
from unittest.mock import patch
from native_observation_fanout import RequiredNativeFanout
from role_separated_native import RoleSeparatedNative,VOTERS,FOLLOWERS
from test_tls_native_worker import RESULT
class Member:
    epoch='test.1';revision='a'*64;lease_ms=1000
    def __init__(self):self.result=dict(RESULT);self.calls=[];self.revoked=False
    def bind_owner(self,owner):self.owner=owner
    def deliver(self,*args):self.calls.append('deliver');return dict(self.result)
    def attempt_simulation(self):self.calls.append('attempt');return dict(self.result)
    def revoke(self):self.revoked=True
    def close(self):self.revoked=True
class RoleTests(unittest.TestCase):
    def setUp(self):
        self.patch=patch('role_separated_native.source_snapshot',return_value={'asset':'pinned'});self.snapshot=self.patch.start();self.addCleanup(self.patch.stop)
        self.members={name:Member() for name in [*VOTERS,*FOLLOWERS]};self.failures=[]
        self.voters=RequiredNativeFanout(VOTERS,{k:self.members[k] for k in VOTERS},scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
        self.core=RoleSeparatedNative(self.voters,{k:self.members[k] for k in FOLLOWERS},lambda:self.failures.append(True));self.core.bind_owner(lambda:True)
    def test_all_agree_publish_native_fields_without_follower_votes(self):
        self.assertEqual(self.core.attempt_simulation(),RESULT);proof=self.core.audit[0]
        self.assertFalse(proof['followersVote']);self.assertEqual(proof['voterDecision']['requiredMembers'],list(VOTERS));self.assertEqual(set(proof['followerResults']),set(FOLLOWERS))
        proof['result']='forged';self.assertEqual(self.core.audit[0]['result'],'AGREES')
    def test_voter_disagreement_is_not_repaired_by_followers(self):
        self.members['lsp'].result['simulationInvoked']=False
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertTrue(all(not self.members[k].calls for k in FOLLOWERS));self.assertEqual(self.failures,[True]);self.assertTrue(all(m.revoked for m in self.members.values()))
    def test_each_follower_difference_blocks_and_revokes_once(self):
        self.members['go'].result['simulationInvoked']=False
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertTrue(self.core.audit[0]['voterDecision']['simulationInvoked']);self.assertEqual(self.failures,[True])
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertEqual(self.failures,[True]);self.assertTrue(all(m.revoked for m in self.members.values()))
    def test_missing_follower_fails_closed(self):
        def missing():raise OSError('owned worker lost')
        self.members['rust'].attempt_simulation=missing
        with self.assertRaises(OSError):self.core.attempt_simulation()
        self.assertEqual(self.failures,[True]);self.assertFalse(self.members['go'].calls)
    def test_nonoperating_result_validation_cannot_be_bypassed(self):
        self.members['go'].result['controlAction']='ALLOW'
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertEqual(self.failures,[True])
    def test_source_change_before_any_native_use_is_refused(self):
        self.snapshot.return_value={'asset':'changed'}
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertTrue(all(not m.calls for m in self.members.values()));self.assertEqual(self.failures,[True])
    def test_failed_durable_hook_still_revokes_all_native_handles(self):
        def bad():raise ValueError('durable revocation unavailable')
        self.core._failure_hook=bad;self.members['go'].result['simulationInvoked']=False
        with self.assertRaises(ValueError):self.core.attempt_simulation()
        self.assertTrue(all(m.revoked for m in self.members.values()))
    def test_exact_roles_distinct_handles_and_scope_required(self):
        for followers in [{}, {'rust':self.members['rust']}, {'rust':self.members['rust'],'go':self.members['rust']}]:
            with self.assertRaises(ValueError):RoleSeparatedNative(self.voters,followers,lambda:None)
        self.members['go'].epoch='wrong'
        with self.assertRaises(ValueError):RoleSeparatedNative(self.voters,{k:self.members[k] for k in FOLLOWERS},lambda:None)
if __name__=='__main__':unittest.main()
