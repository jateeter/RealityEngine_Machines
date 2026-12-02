import unittest
from independent_protection import IndependentProtection


def sample(**changes):
    return {'observedAtMs': 0, 'stateSHA256': 'a'*64, 'quality': 'GOOD',
            'voltageV': '230', 'frequencyHz': '60', 'storedEnergyKWh': '5',
            'storagePowerKw': '0', 'pccImportKw': '2',
            'controllerAvailable': True, 'communicationsAvailable': True, **changes}


def command(**changes):
    return {'id': 'protection', 'storagePowerKw': '2', 'expectedStateSHA256': 'a'*64, **changes}


class ProtectionTests(unittest.TestCase):
    def test_independent_charge_and_discharge_predictions(self):
        relay = IndependentProtection()
        result = relay.evaluate(sample(), command(), 0)
        self.assertTrue(result['allowSimulatedDispatch'])
        self.assertEqual(result['predicted']['nextStoredEnergyKWh'], '4.375')
        self.assertEqual(result['predicted']['netImportKw'], '0')
        result = relay.evaluate(sample(), command(storagePowerKw='-2'), 0)
        self.assertEqual(result['predicted']['nextStoredEnergyKWh'], '5.450')
        self.assertEqual(result['predicted']['netImportKw'], '4')

    def test_inclusive_voltage_frequency_bounds(self):
        for voltage in ['207', '253']:
            for frequency in ['59.5', '60.5']:
                with self.subTest(voltage=voltage, frequency=frequency):
                    self.assertTrue(IndependentProtection().evaluate(sample(voltageV=voltage, frequencyHz=frequency), command(), 0)['allowSimulatedDispatch'])

    def test_trip_detection_independent_of_controller_and_comms(self):
        relay = IndependentProtection()
        result = relay.evaluate(sample(frequencyHz='61', controllerAvailable=False, communicationsAvailable=False), command(), 0)
        self.assertEqual(result['state'], 'TRIPPED')
        self.assertTrue(result['localTripDemand'])
        self.assertFalse(result['physicalTripPerformed'])
        restored = relay.evaluate(sample(), command(), 1)
        self.assertEqual(restored['state'], 'TRIPPED')
        self.assertIn('FREQUENCY_OUT_OF_RANGE', restored['reasons'])

    def test_voltage_energy_and_measured_power_trips(self):
        for fields in [{'voltageV': '206.9'}, {'storedEnergyKWh': '11'}, {'storagePowerKw': '5'}, {'pccImportKw': '7'}]:
            with self.subTest(fields=fields):
                self.assertEqual(IndependentProtection().evaluate(sample(**fields), command(), 0)['state'], 'TRIPPED')

    def test_unknown_and_stale_have_no_numeric_prediction(self):
        for fields, at in [({'quality': 'UNKNOWN', 'storedEnergyKWh': None}, 0), ({}, 2001), ({'observedAtMs': 2}, 1)]:
            result = IndependentProtection().evaluate(sample(**fields), command(), at)
            self.assertEqual(result['state'], 'HOLD')
            self.assertIsNone(result['predicted'])

    def test_clock_rollback_holds(self):
        relay = IndependentProtection()
        relay.evaluate(sample(), command(), 10)
        result = relay.evaluate(sample(), command(), 9)
        self.assertIn('EVALUATION_CLOCK_REGRESSED', result['reasons'])
        self.assertFalse(result['allowSimulatedDispatch'])

    def test_unavailable_controller_holds_but_does_not_clear_trip(self):
        result = IndependentProtection().evaluate(sample(controllerAvailable=False), command(), 0)
        self.assertEqual(result['state'], 'HOLD')

    def test_command_limits_reserve_and_inconsistent_readback(self):
        for fields, request, reason in [({}, {'storagePowerKw': '9'}, 'REQUESTED_POWER_LIMIT'),
                ({'storedEnergyKWh': '3'}, {}, 'REQUESTED_ENERGY_RESERVE_OR_CAPACITY'),
                ({'pccImportKw': '1'}, {}, 'INCONSISTENT_POWER_READBACK'),
                ({'stateSHA256': 'b'*64}, {}, 'SENSOR_STATE_BINDING_MISMATCH')]:
            result = IndependentProtection().evaluate(sample(**fields), command(**request), 0)
            self.assertFalse(result['allowSimulatedDispatch'])
            self.assertIn(reason, result['reasons'])

    def test_invalid_units_and_fabricated_fields_refused(self):
        for fields in [{'voltageV': '230 V'}, {'frequencyHz': 'NaN'}, {'override': True}]:
            with self.assertRaises(ValueError):
                IndependentProtection().evaluate(sample(**fields), command(), 0)
