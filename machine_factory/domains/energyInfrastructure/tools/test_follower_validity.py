import unittest
from copy import deepcopy
from run_voter_core_parity import cases,validate_validity_records
from run_follower_classifier import compare_followers

class ValidityFixtureTests(unittest.TestCase):
    def test_all_26_named_cases_are_bounded_and_explicit(self):
        rows=cases('validity');validate_validity_records(rows)
        self.assertEqual(len(rows),26)
        self.assertTrue({'clock-regressed','owner-lost-at-use','source-ttl-expired','composition-mutated','restarted','bad-ingress-clears-lease'}<=set(r['id'] for r in rows))
    def test_invalid_input_boolean_duplicate_and_extra_authority_rejected(self):
        for mutate in [lambda r:r[0]['input'].__setitem__(0,True),lambda r:r[0].update(approved=True),lambda r:r.append(deepcopy(r[0])),lambda r:r[0].update(held=[0]*31)]:
            rows=cases('validity');mutate(rows)
            with self.assertRaises(ValueError):validate_validity_records(rows)
    def test_matching_unsafe_native_denial_case_cannot_pass_oracle(self):
        rows=[r for r in cases('validity') if r['id']=='owner-lost-at-use']
        voters={v:{'voter':v,'cases':[{'id':rows[0]['id'],'output':[1,1,0]+[0]*13}]} for v in ['cpp','lsp','scala']}
        result=compare_followers(voters,{},rows)
        self.assertEqual(result['result'],'VOTER_DISAGREEMENT');self.assertTrue(result['voters']['threeOfThreeAgreement'])

if __name__=='__main__':unittest.main()
