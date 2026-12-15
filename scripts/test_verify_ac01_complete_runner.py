"""Refuse portable evidence that promotes fixtures or loses native evidence."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

API = runpy.run_path(str(Path(__file__).with_name('verify-ac01-complete-runner.py')))


class PortableCompleteEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = json.loads(API['EVIDENCE'].read_text())

    def refuse(self, mutate):
        value = deepcopy(self.value);mutate(value)
        with self.assertRaises(ValueError):API['verify'](value)

    def test_original_rehearsal_integrity(self):
        value = API['verify'](deepcopy(self.value))
        self.assertEqual(value['result'], 'PASS');self.assertFalse(value['completeCaseExecuted'])

    def test_no_actual_case_promotion(self):
        self.refuse(lambda v: v['result'].update(completeCaseExecuted=True))

    def test_no_fixture_review_promotion(self):
        self.refuse(lambda v: v['result']['validation']['criteria'][2].update(status='OBSERVED_PASS_REVIEWED_SIMULATION'))

    def test_all_criteria_required(self):
        self.refuse(lambda v: v['result']['validation']['criteria'].pop())

    def test_missing_native_voter(self):
        self.refuse(lambda v: v['owners'][0]['audit'][0]['memberResults'].pop('rust'))

    def test_changed_fixture_signature(self):
        self.refuse(lambda v: v['fixtureReviewEnvelope'].update(signature='AAAA'))

    def test_false_readback(self):
        self.refuse(lambda v: v['owners'][0].update(readbackSHA256='0'*64))

    def test_false_service_continuity(self):
        self.refuse(lambda v: v['finalTrip'].update(criticalServedW=2000))


if __name__=='__main__':unittest.main()
