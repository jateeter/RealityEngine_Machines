import unittest
from review_ac01_r05 import assess


class ProtectionReview(unittest.TestCase):
    def test_nominal_budget_and_detection_scope(self):
        r=assess();self.assertTrue(r['checksPass'])
        self.assertAlmostEqual(r['frequencyThresholdCrossingMs'],34.657359,places=5)
        self.assertAlmostEqual(r['frequencyAfter100msHz'],60.8646647168,places=9)
        self.assertEqual(r['seriesIsolationAfterTripMs'],5)
        self.assertEqual(r['mechanicalOpenAfterTripMs'],100)
        self.assertAlmostEqual(r['totalUnservedEnergyWhAtWindowEnd'],0.22916666666666666)
        self.assertEqual(r['oneStepServiceAccountingBoundJ'],3)
        self.assertFalse(r['endToEndWallClockTripBoundEstablished'])
        self.assertFalse(r['completeCaseExecuted'])

    def test_critical_service_is_distinct_from_total_load(self):
        r=assess();self.assertAlmostEqual(r['criticalUnservedEnergyWhAtWindowEnd'],0.15277777777777776)
        self.assertLess(r['continuousCutoffAfterTripMs'],r['discreteCutoffAfterTripMs'])
        self.assertLess(r['discreteCutoffAfterTripMs']-r['continuousCutoffAfterTripMs'],1)


if __name__=='__main__':unittest.main()
