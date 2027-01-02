import unittest
from tn2387_runtime_preflight import assess


class RuntimePreflight(unittest.TestCase):
    def fixture(self):
        value = {name: 'fixture-only' for name in (
            'sourceCommits', 'corpusHash', 'imageDigests', 'configurationHash',
            'addressLayoutHash', 'sourceCohortHash', 'testHarnessHash',
            'memoryBudgetBytes', 'retentionLimits', 'windowReceipt', 'identityEpochEvidence')}
        return dict(value, targetRelease='V0.0.4', freePorts=True,
                    requiredSpan=20206, reCapacity=20206, peCapacity=20212)

    def test_slack_is_valid_but_never_qualification(self):
        result = assess(self.fixture())
        self.assertEqual(result['failures'], [])
        self.assertFalse(result['executionQualified'])

    def test_undersized_either_side_refused(self):
        for key in ('reCapacity', 'peCapacity'):
            value = self.fixture()
            value[key] = 20203
            self.assertIn(key.upper(), assess(value)['failures'])

    def test_absent_pins_window_and_epoch_refused(self):
        value = self.fixture()
        for key in ('sourceCohortHash', 'windowReceipt', 'identityEpochEvidence'):
            del value[key]
        self.assertEqual(len(assess(value)['failures']), 3)

    def test_wrong_release_and_free_ports_refused(self):
        value = self.fixture()
        value.update(targetRelease='V0.0.3', freePorts=False)
        self.assertEqual(len(assess(value)['failures']), 2)

    def test_invalid_dimension_refused(self):
        for span in (True, 0, -1, '20206', None):
            value = self.fixture()
            value['requiredSpan'] = span
            self.assertIn('REQUIRED_SPAN', assess(value)['failures'])


if __name__ == '__main__':
    unittest.main()
