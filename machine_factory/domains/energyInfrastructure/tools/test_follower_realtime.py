import unittest
from run_follower_realtime import realtime_cases
from run_voter_core_parity import cases,validate_validity_records
class RealtimeFixtures(unittest.TestCase):
    def test_real_deadline_and_recovery_oracles_are_explicit(self):
        rows=realtime_cases();validate_validity_records(cases('validity')+rows)
        self.assertEqual([r['expected'][:3] for r in rows],[[1,1,0],[1,0,0],[1,0,0],[1,0,1]])
        self.assertEqual(len({r['id'] for r in rows}),4)
if __name__=='__main__':unittest.main()
