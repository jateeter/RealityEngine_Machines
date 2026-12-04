"""Unit boundary spies only; actual native probe supplies runtime evidence."""
from copy import deepcopy
import unittest
from native_observation_fanout import RequiredNativeFanout

RESULT={'ingested':True,'simulationInvoked':True,'reason':'SIMULATION_ALLOWED','simulationCallbacks':1,'nativePeCoreSourceRegistered':True,'acceptedDomainSourceActivationPerformed':False,'controlAction':'DENY','behavioralCasesRun':0}

class Member:
    epoch='unit.1';revision='a'*64;lease_ms=1000
    def __init__(self,result=None,fail=False):self.result=deepcopy(RESULT if result is None else result);self.fail=fail;self.revocations=0;self.calls=0
    def bind_owner(self,fn):self.owner=fn
    def revoke(self):self.revocations+=1
    def deliver(self,*args):
        self.calls+=1
        if self.fail:raise ValueError('Unit member failure')
        return deepcopy(self.result)

class NativeFanoutTests(unittest.TestCase):
    def group(self,second=None):
        members={'a':Member(),'b':second or Member(),'c':Member()}
        group=RequiredNativeFanout(['a','b','c'],members);group.bind_owner(lambda:True)
        return group,members
    def test_required_members_cannot_be_silently_dropped(self):
        with self.assertRaises(ValueError):RequiredNativeFanout(['a','b'],{'a':Member()})
    def test_duplicate_handles_cannot_count_as_members(self):
        same=Member()
        with self.assertRaises(ValueError):RequiredNativeFanout(['a','b'],{'a':same,'b':same})
    def test_mismatched_grant_scope_refused(self):
        second=Member();second.epoch='other'
        with self.assertRaises(ValueError):self.group(second)
    def test_all_required_acknowledgements_returned(self):
        group,members=self.group();result=group.deliver([0]*32,0,0,1000)
        self.assertEqual(list(result['memberResults']),['a','b','c']);self.assertTrue(result['simulationInvoked'])
        self.assertEqual([v.calls for v in members.values()],[1,1,1])
    def test_member_failure_revokes_every_member_and_stops_later_delivery(self):
        group,members=self.group(Member(fail=True))
        with self.assertRaises(ValueError):group.deliver([],0,0,0)
        self.assertEqual([v.calls for v in members.values()],[1,1,0]);self.assertEqual([v.revocations for v in members.values()],[1,1,1])
        with self.assertRaises(ValueError):group.deliver([],0,0,0)
    def test_disagreement_cannot_be_reported_as_success(self):
        changed={**RESULT,'simulationCallbacks':2};group,members=self.group(Member(changed))
        with self.assertRaisesRegex(ValueError,'disagree'):group.deliver([],0,0,0)
        self.assertTrue(all(v.revocations==1 for v in members.values()))
    def test_forged_authority_result_refused(self):
        group,members=self.group(Member({**RESULT,'controlAction':'ALLOW'}))
        with self.assertRaises(ValueError):group.deliver([],0,0,0)
        self.assertTrue(all(v.revocations==1 for v in members.values()))
    def test_revocation_attempts_all_members_after_one_error(self):
        group,members=self.group()
        def broken():raise ValueError('Unit revocation storage failure')
        members['b'].revoke=broken
        with self.assertRaises(ValueError):group.revoke()
        self.assertEqual(members['a'].revocations,1);self.assertEqual(members['c'].revocations,1)
        self.assertFalse(members['a'].owner())


class FanoutCommandBoundaryTests(unittest.TestCase):
    group = NativeFanoutTests.group
    def test_command_boundary_preserves_exact_member_evidence(self):
        group,_=self.group();result=group.deliver([],0,0,0)
        self.assertEqual(RequiredNativeFanout.validate_for_core(group,result),result)
        variants=[]
        x=deepcopy(result);x['memberResults'].pop('b');variants.append(x)
        x=deepcopy(result);x['requiredMembers']=['a','b'];variants.append(x)
        x=deepcopy(result);x['memberResults']['b']['simulationInvoked']=False;variants.append(x)
        x=deepcopy(result);x['fanoutScope']='DEPLOYED_QUORUM';variants.append(x)
        x=deepcopy(result);x['memberResults']['b']['controlAction']='ALLOW';variants.append(x)
        for x in variants:
            with self.assertRaises(ValueError):RequiredNativeFanout.validate_for_core(group,x)

    def test_fanout_payload_cannot_be_substituted_for_single_core(self):
        group,_=self.group();result=group.deliver([],0,0,0)
        with self.assertRaises(ValueError):RequiredNativeFanout.validate_for_core(Member(),result)

    def test_three_runtime_label_requires_exact_member_set(self):
        with self.assertRaises(ValueError):RequiredNativeFanout(['a','b'],{'a':Member(),'b':Member()},
            scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
