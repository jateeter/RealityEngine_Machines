from copy import deepcopy
import unittest
from run_voter_core_parity import compare, VOTERS

class VoterCoreParityTests(unittest.TestCase):
    def setUp(self):
        self.fixtures=[{'id':'one','expected':[1]+[0]*15}]
        self.replies={v:{'voter':v,'cases':[{'id':'one','output':[1]+[0]*15}]} for v in VOTERS}
    def test_three_voters_and_oracle_must_agree(self):
        self.assertEqual(compare(self.replies,self.fixtures)['result'],'PASS')
    def test_two_of_three_is_disagreement(self):
        self.replies['cpp']['cases'][0]['output']=[0,1]+[0]*14
        report=compare(self.replies,self.fixtures)
        self.assertFalse(report['threeOfThreeAgreement']);self.assertEqual(report['disagreementCases'],['one'])
    def test_same_wrong_answer_fails_oracle(self):
        for v in VOTERS:self.replies[v]['cases'][0]['output']=[0]*16
        report=compare(self.replies,self.fixtures)
        self.assertTrue(report['threeOfThreeAgreement']);self.assertNotEqual(report['result'],'PASS')
    def test_missing_voter_cannot_be_replaced_by_a_follower(self):
        self.replies['go']=self.replies.pop('cpp')
        with self.assertRaises(ValueError):compare(self.replies,self.fixtures)
    def test_forged_voter_identity_refused(self):
        self.replies['lsp']['voter']='cpp'
        with self.assertRaises(ValueError):compare(self.replies,self.fixtures)
    def test_missing_cases_refused(self):
        self.replies['scala']['cases']=[]
        with self.assertRaises(ValueError):compare(self.replies,self.fixtures)
    def test_nonbinary_and_boolean_outputs_refused(self):
        for value in [True,0.5,float('nan')]:
            r=deepcopy(self.replies);r['lsp']['cases'][0]['output'][0]=value
            with self.assertRaises(ValueError):compare(r,self.fixtures)
    def test_no_empty_coverage_pass(self):
        with self.assertRaises(ValueError):compare({v:{'voter':v,'cases':[]} for v in VOTERS},[])
    def test_unknown_profile_cannot_silently_use_classifier(self):
        from run_voter_core_parity import cases
        with self.assertRaises(ValueError):cases('unrecognized-qualification-profile')
