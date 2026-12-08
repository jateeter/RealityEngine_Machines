import unittest
from fractions import Fraction as F
from review_ac01_r04 import QUANTUM as Q, floor_counter, interval_error, assess


class MeteringReview(unittest.TestCase):
    def test_nominal_audit(self):
        r=assess();self.assertTrue(r['checksPass']);self.assertFalse(r['physicalUncertaintyBudgetComplete']);self.assertIsNone(r['carbonIntensity']);self.assertEqual(len(r['rows']),10)

    def test_interval_can_overstate_despite_floor(self):
        error=interval_error(Q*F(99,100),Q*F(101,100))
        self.assertEqual(error,Q*F(98,100));self.assertLess(abs(error),Q)

    def test_residue_carries_and_telescopes(self):
        points=[Q*F(x,10) for x in (0,7,14,21,28,35)]
        errors=[interval_error(a,b) for a,b in zip(points,points[1:])]
        self.assertEqual(sum(errors),interval_error(points[0],points[-1]))
        self.assertEqual(floor_counter(points[-1]),3)

    def test_tiny_interval_not_claimed_precise(self):
        self.assertEqual(floor_counter(Q*F(1,100)),0)
        self.assertEqual(interval_error(0,Q*F(1,100)),-Q*F(1,100))


if __name__=='__main__':unittest.main()
