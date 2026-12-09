import unittest
from run_r01_boundaries import cases,screens

class R01BoundaryTests(unittest.TestCase):
    def test_matrix_has_distinct_ids_and_all_required_boundary_pairs(self):
        rows=cases();ids={r['id'] for r in rows};self.assertEqual(len(ids),len(rows))
        for name in ['charge','discharge','step','import','export']:
            self.assertIn(name+'-at-ceiling',ids);self.assertIn(name+'-over-ceiling',ids)
        for name in ['reserve-exact','reserve-below','capacity-exact','capacity-above','proposal-at-expiry','state-age-at-ceiling','state-age-over-ceiling','changed-load-100W-import']:
            self.assertIn(name,ids)
    def test_real_screen_and_independent_exact_oracles(self):
        rows=screens();self.assertEqual(len(rows),28)
        self.assertTrue(all(r['result']=='PASS' and r['layer']=='ACTUAL_PROPOSAL_SCREEN_NOT_NATIVE_EXECUTION' for r in rows))

if __name__=='__main__':unittest.main()
