import unittest
from copy import deepcopy
from run_voter_core_parity import cases,validate_perception_records
from run_follower_classifier import compare_followers

class PerceptionSliceTests(unittest.TestCase):
    def test_lifecycle_oracles(self):
        rows=cases('perception');validate_perception_records(rows)
        self.assertEqual([r['id'] for r in rows],['never-fed','fresh-eligible','fresh-held','fresh-unknown','paused','removed','ttl-expired','refreshed'])
        self.assertEqual(len({tuple(r['input']) for r in rows if r['id'].startswith('fresh-')}),3)
        for row in rows:
            fresh=row['id'].startswith('fresh-') or row['id']=='refreshed'
            self.assertEqual(row['expected'][:4],[int(row['id']!='removed'),int(fresh),int(fresh),int(not fresh)])
    def test_false_bridge_boolean_binary_and_duplicates_rejected(self):
        for mutate in [lambda r:r[0].update(bridgeClassifier=False),lambda r:r[0]['input'].__setitem__(0,True),lambda r:r.append(deepcopy(r[0]))]:
            rows=cases('perception');mutate(rows)
            with self.assertRaises(ValueError):validate_perception_records(rows)
    def test_all_agreeing_wrong_lifecycle_is_failure(self):
        rows=cases('perception')
        voters={name:{'voter':name,'cases':[{'id':r['id'],'output':[0]*16} for r in rows]} for name in ['cpp','lsp','scala']}
        result=compare_followers(voters,{},rows)
        self.assertEqual(result['result'],'VOTER_DISAGREEMENT')
        self.assertTrue(result['voters']['threeOfThreeAgreement'])
        self.assertFalse(any(result['voters']['expectedOutputAgreement'].values()))

if __name__=='__main__':unittest.main()
