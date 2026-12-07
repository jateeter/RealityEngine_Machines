import unittest
from fractions import Fraction as F
from review_ac01_r02 import assess, timing


class ResponseReview(unittest.TestCase):
    def test_nominal(self):
        report = assess()
        self.assertTrue(report['nominalTimingChecksPass'])
        self.assertEqual([x['firstSampleInBandMs']['decimal'] for x in report['steps']], [0,3500,3500,1500,3500])
        self.assertEqual(report['minimumSampledDeadlineMarginMs']['decimal'], 500)
        self.assertFalse(report['completeCaseExecuted'])

    def test_band_is_not_exact_target(self):
        band, target, first = timing(3000,500,850,50,250)
        self.assertLess(band,4000)
        self.assertEqual(first,4000)
        self.assertGreater(target,4000)

    def test_sampling_can_miss_continuous_deadline(self):
        band, target, first = timing(3000,1049,1000,50,250)
        self.assertEqual(band,3999)
        self.assertEqual(first,4000)
        self.assertEqual(timing(3000,1051,1000,50,250)[2],4250)

    def test_already_in_tolerance(self):
        self.assertEqual(timing(25,500,1000,50,250)[0],0)

    def test_invalid_parameters(self):
        for args in [(-1,500,1000,50,250),(3000,-1,1000,50,250),(3000,500,0,50,250),(3000,500,1000,-1,250),(3000,500,1000,50,0)]:
            with self.assertRaises(ValueError): timing(*args)


if __name__ == '__main__': unittest.main()
