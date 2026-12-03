from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from durable_protection import DurableProtection
from test_independent_protection import sample, command


class DurableRelayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)/'relay'
        self.relay = DurableProtection.create(self.directory, 'b'*64)

    def test_trip_opens_breaker_and_nominal_restart_cannot_reclose(self):
        result = self.relay.evaluate(sample(voltageV='260'), command(), 0)
        self.assertEqual(result['breaker']['position'], 'OPEN')
        reopened = DurableProtection(self.directory, 'b'*64)
        result = reopened.evaluate(sample(), command(), 1)
        self.assertFalse(result['allowSimulatedDispatch'])
        self.assertEqual(result['breaker']['position'], 'OPEN')
        self.assertIn('VOLTAGE_OUT_OF_RANGE', result['breaker']['tripReasons'])

    def test_healthy_closed_is_not_operating_permission(self):
        result = self.relay.evaluate(sample(), command(), 0)
        self.assertTrue(result['allowSimulatedDispatch'])
        self.assertEqual(result['breaker']['position'], 'CLOSED')
        self.assertEqual(result['controlAction'], 'DENY')
        self.assertFalse(result['breaker']['physicalOperationPerformed'])

    def test_trip_survives_abrupt_exit_inside_interlock(self):
        code = """
import json,os,sys
from durable_protection import DurableProtection
r=DurableProtection(sys.argv[1], 'b'*64)
with r.execution_interlock():
    result=r.evaluate(json.loads(sys.argv[2]),json.loads(sys.argv[3]),0)
    if result['breaker']['position']!='OPEN': os._exit(1)
    os._exit(57)
"""
        child = subprocess.run([sys.executable, '-c', code, str(self.directory), json.dumps(sample(frequencyHz='61')), json.dumps(command())], cwd=Path(__file__).parent, timeout=10)
        self.assertEqual(child.returncode, 57)
        self.assertEqual(DurableProtection(self.directory, 'b'*64).snapshot()['position'], 'OPEN')

    def test_wrong_binding_missing_and_recreate_fail_closed(self):
        with self.assertRaises(ValueError): DurableProtection(self.directory, 'c'*64)
        with self.assertRaises(ValueError): DurableProtection(Path(self.temp.name), 'b'*64)
        with self.assertRaises(FileExistsError): DurableProtection.create(self.directory, 'b'*64)

    def test_other_handle_cannot_cross_held_interlock(self):
        other = DurableProtection(self.directory, 'b'*64)
        with self.relay.execution_interlock():
            with self.assertRaises(sqlite3.OperationalError): other.evaluate(sample(), command(), 0)
        other.evaluate(sample(voltageV='260'), command(), 0)
        self.assertFalse(self.relay.evaluate(sample(), command(), 1)['allowSimulatedDispatch'])

    def test_clock_highwater_survives_restart(self):
        self.relay.evaluate(sample(), command(), 10)
        result = DurableProtection(self.directory, 'b'*64).evaluate(sample(), command(), 9)
        self.assertIn('EVALUATION_CLOCK_REGRESSED', result['reasons'])
        self.assertFalse(result['allowSimulatedDispatch'])

    def test_corruption_cannot_restore_closed_state(self):
        self.relay.evaluate(sample(voltageV='260'), command(), 0)
        with closing(sqlite3.connect(self.relay.path)) as c, c: c.execute("UPDATE protection SET breaker='CLOSED'")
        with self.assertRaises(ValueError): DurableProtection(self.directory, 'b'*64)

    def test_bad_command_does_not_discard_detected_fault(self):
        with self.assertRaises(ValueError): self.relay.evaluate(sample(voltageV='260'), command(storagePowerKw='NaN'), 0)
        self.assertEqual(DurableProtection(self.directory, 'b'*64).snapshot()['position'], 'OPEN')

    def test_changed_source_contract_requires_requalification(self):
        with closing(sqlite3.connect(self.relay.path)) as c, c: c.execute("UPDATE protection SET contract='obsolete'")
        with self.assertRaises(ValueError): DurableProtection(self.directory, 'b'*64)
