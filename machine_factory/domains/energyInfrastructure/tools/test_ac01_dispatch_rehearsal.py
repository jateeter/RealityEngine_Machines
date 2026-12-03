import copy
import unittest
from run_ac01_dispatch_rehearsal import run, verify

class DispatchRehearsalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run()

    def test_actual_readback(self):
        report = self.result['report']
        self.assertEqual(report['result'], 'PASS')
        self.assertEqual(report['finalStoredEnergyKWh'], '4.600')
        self.assertEqual(report['acceptanceStatus'], 'NOT_RUN')
        self.assertEqual((report['appliedSteps'], report['deniedSteps']), (3, 3))

    def test_tampering_is_detected(self):
        for field, value in [('storedEnergyKWh', '5'), ('power', {'rawValue': 999})]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.result['trace'])
                data['events'][0]['after'][field] = value
                data['events'][0]['receipt']['observation'][field] = value
                with self.assertRaises(ValueError):
                    verify(data)

    def test_denial_cannot_claim_application(self):
        data = copy.deepcopy(self.result['trace'])
        data['events'][3]['receipt']['applied'] = True
        with self.assertRaises(ValueError):
            verify(data)

    def test_missing_step_refused(self):
        data = copy.deepcopy(self.result['trace'])
        data['events'].pop()
        with self.assertRaises(ValueError):
            verify(data)
