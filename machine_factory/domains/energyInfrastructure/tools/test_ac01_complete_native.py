"""Controller/validator test doubles; these are not native engine execution."""
from copy import deepcopy
import time
import unittest
from unittest.mock import patch
from ac01_complete_native import CompleteNativeGroup, PROFILE
from ac01_complete_validation import validate_votes, validate_trip, protection_oracle
from ac01_review_overlay import ROOT


def result():
    return {'ingested': True, 'simulationInvoked': True, 'reason': 'fixture',
            'simulationCallbacks': 1, 'nativePeCoreSourceRegistered': True,
            'acceptedDomainSourceActivationPerformed': False,
            'controlAction': 'DENY', 'behavioralCasesRun': 0}


class Member:
    epoch='fixture';revision='fixture';lease_ms=1000
    def __init__(self):self.answer=result();self.calls=0;self.revocations=0
    def bind_owner(self, validator):self.validator=validator
    def revoke(self):self.revocations+=1
    def close(self):pass
    def attempt_simulation(self):self.calls+=1;return deepcopy(self.answer)
    def deliver(self, *args):return self.attempt_simulation()


class CompleteNativeTests(unittest.TestCase):
    def setUp(self):
        self.names=tuple('unit.'+str(i) for i in range(5));self.members={n:Member() for n in self.names}
        self.failures=[];self.pins=patch('ac01_complete_native.source_snapshot',return_value={'fixture':'unchanged'})
        self.pins.start();self.addCleanup(self.pins.stop)

    def group(self, deadline=None):
        g=CompleteNativeGroup(self.names,self.members,lambda:self.failures.append(True),
            int(time.time()*1000)+10000 if deadline is None else deadline)
        g.bind_owner(lambda:True);return g

    def test_all_five_are_required_and_recorded(self):
        group=self.group();self.assertEqual(group.attempt_simulation(),result())
        self.assertEqual(set(group.audit[0]['memberResults']),set(self.names))
        self.assertEqual(group.audit[0]['followers'],[])

    def test_one_disagreement_revokes_every_member(self):
        self.members[self.names[-1]].answer['simulationInvoked']=False
        group=self.group()
        with self.assertRaises(ValueError):group.attempt_simulation()
        self.assertEqual(self.failures,[True]);self.assertTrue(all(m.revocations for m in self.members.values()))
        self.assertEqual(group.audit[-1]['result'],'REFUSED')

    def test_no_missing_or_aliased_member(self):
        self.members.pop(self.names[-1])
        with self.assertRaises(ValueError):self.group()
        self.members[self.names[-1]]=self.members[self.names[0]]
        with self.assertRaises(ValueError):self.group()

    def test_expired_review_never_invokes_member(self):
        group=self.group(1)
        with self.assertRaises(ValueError):group.attempt_simulation()
        self.assertTrue(all(m.calls==0 for m in self.members.values()))

    def test_source_drift_never_publishes_agreement(self):
        group=self.group()
        with patch('ac01_complete_native.source_snapshot',return_value={'fixture':'changed'}):
            with self.assertRaises(ValueError):group.attempt_simulation()
        self.assertTrue(all(m.calls==0 for m in self.members.values()))

    def owner(self):
        group=self.group()
        for method in ['attempt_simulation','deliver','attempt_simulation','attempt_simulation','attempt_simulation']:
            getattr(group,method)()
        audit=group.audit
        trace=[{'sequence':i*5+j+1,'member':n,'method':e['method'],'result':deepcopy(e['memberResults'][n]),
                'startedMonotonicNs':(i*5+j)*10,'finishedMonotonicNs':(i*5+j)*10+1}
               for i,e in enumerate(audit) for j,n in enumerate(self.names)]
        return {'votingProfile':PROFILE,'voters':list(self.names),'followers':[],'audit':audit,'trace':trace}

    def test_trace_and_audit_join_refuses_missing_or_disagreeing_vote(self):
        owner=self.owner();validate_votes(owner,self.names)
        owner['audit'][0]['memberResults'].pop(self.names[-1])
        with self.assertRaises(ValueError):validate_votes(owner,self.names)
        owner=self.owner();owner['trace'][0]['result']['reason']='contradiction'
        with self.assertRaises(ValueError):validate_votes(owner,self.names)

    def test_historical_follower_role_is_not_current_vote_proof(self):
        owner=self.owner();owner['followersVote']=False
        with self.assertRaises(ValueError):validate_votes(owner,self.names)


class CompleteProtectionTests(unittest.TestCase):
    def fixture(self):
        oracle=protection_oracle(ROOT);cut=oracle['discreteCutoffAfterTripMs']
        readings=[{'elapsedMs':t,'criticalServedW':2000 if t<cut else 0,
                   'effectiveIsolation':'CLOSED' if t<5 else 'OPEN',
                   'pccPowerW':2000 if t<5 else 0,'frequencyHz':60.8 if t<5 else None}
                  for t in [0,5,*range(10,1001,10)]]
        final={**readings[-1],'storagePowerW':0,'unservedEnergyWh':oracle['totalUnservedEnergyWhAtWindowEnd']}
        return {'physicalOperationPerformed':False,'serviceContinuityInferred':False,
                'readings':readings,'final':final},oracle

    def test_expected_finite_service_loss_is_checked(self):
        trip,oracle=self.fixture();validate_trip(trip,oracle)
        self.assertGreater(trip['final']['unservedEnergyWh'],0)

    def test_false_continuity_frequency_loss_or_missing_samples_refuses(self):
        for kind in ('continuity','frequency','energy','samples','critical'):
            with self.subTest(kind=kind):
                trip,oracle=self.fixture()
                if kind=='continuity':trip['serviceContinuityInferred']=True
                if kind=='frequency':trip['readings'][1]['frequencyHz']=60
                if kind=='energy':trip['final']['unservedEnergyWh']=0
                if kind=='samples':trip['readings'].pop()
                if kind=='critical':trip['final']['criticalServedW']=2000
                with self.assertRaises(ValueError):validate_trip(trip,oracle)


if __name__=='__main__':unittest.main()
