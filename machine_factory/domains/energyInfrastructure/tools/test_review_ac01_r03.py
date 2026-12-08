import unittest
from review_ac01_r03 import assess, equilibrium


class ElectricalReview(unittest.TestCase):
    def test_convergence_and_conservation(self):
        result=assess()
        self.assertTrue(result['allChecksPass'])
        self.assertFalse(result['completeCaseExecuted'])
        self.assertEqual(result['formalDisposition'],'PENDING_INDEPENDENT_REVIEW')
        self.assertEqual(len(result['runs']),3)

    def test_no_load_and_export(self):
        self.assertEqual(equilibrium(0),240)
        self.assertGreater(equilibrium(-1000),240)
        self.assertLess(equilibrium(6000),240)

    def test_collapse_boundary_refused(self):
        with self.assertRaises(ValueError): equilibrium(180000)
        with self.assertRaises(ValueError): equilibrium(180001)


if __name__=='__main__': unittest.main()
