import unittest
from copy import deepcopy
from run_follower_classifier import compare_followers

class FollowerComparisonTests(unittest.TestCase):
    def setUp(self):
        self.fixture=[{'id':'case','input':[0]*32,'seedOutput':[0]*16,'expected':[0]*16}]
        self.voters={name:{'voter':name,'cases':[{'id':'case','output':[0]*16}]} for name in ['cpp','lsp','scala']}
        self.followers={name:{'follower':name,'cases':[{'id':'case','output':[0]*16}]} for name in ['rust','go']}
    def test_both_followers_agree_without_voting(self):
        result=compare_followers(self.voters,self.followers,self.fixture)
        self.assertEqual(result['result'],'PASS');self.assertFalse(result['followersVote'])
    def test_follower_difference_cannot_change_voter_decision(self):
        self.followers['go']['cases'][0]['output'][1]=1
        result=compare_followers(self.voters,self.followers,self.fixture)
        self.assertEqual(result['result'],'FOLLOWER_DISAGREEMENT')
        self.assertEqual(result['voters']['result'],'PASS');self.assertEqual(result['followers']['go']['differentCases'],['case'])
    def test_no_follower_reference_when_voters_disagree(self):
        self.voters['scala']['cases'][0]['output'][1]=1
        result=compare_followers(self.voters,self.followers,self.fixture)
        self.assertEqual(result['result'],'VOTER_DISAGREEMENT');self.assertEqual(result['followers']['go'],'not-compared')
    def test_missing_duplicate_identity_and_nonbinary_rows_refused(self):
        for mutate in [lambda x:x.pop('go'),lambda x:x['go'].update(follower='rust'),lambda x:x['go']['cases'][0].update(id='other'),lambda x:x['go']['cases'][0]['output'].__setitem__(0,True)]:
            followers=deepcopy(self.followers);mutate(followers)
            with self.assertRaises(ValueError):compare_followers(self.voters,followers,self.fixture)

if __name__=='__main__':unittest.main()
