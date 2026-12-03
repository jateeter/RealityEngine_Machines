import unittest
from simulated_pcc_breaker import SimulatedPccBreaker


class BreakerModelTests(unittest.TestCase):
    def test_contact_changes_after_latency_not_intent(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True)
        self.assertEqual(b.command('CLOSE',100)['position'],'OPEN')
        self.assertEqual(b.advance(150,trip=False,close_permitted=True)['position'],'OPEN')
        self.assertEqual(b.advance(200,trip=False,close_permitted=True)['position'],'CLOSED')
        self.assertEqual(b.command('OPEN',200)['position'],'CLOSED')
        self.assertEqual(b.advance(300,trip=False,close_permitted=False)['position'],'OPEN')

    def test_lost_close_permission_cancels_inflight_close(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        self.assertEqual(b.advance(200,trip=False,close_permitted=False)['position'],'OPEN')
        self.assertIsNone(b.readback()['pending'])
        b.advance(300,trip=False,close_permitted=True)
        self.assertEqual(b.readback()['position'],'OPEN')

    def test_trip_series_contact_latches_while_pcc_contact_is_delayed(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        b.advance(200,trip=False,close_permitted=True)
        r=b.advance(300,trip=True,close_permitted=True)
        self.assertEqual(r['position'],'CLOSED');self.assertEqual(r['effectiveIsolation'],'OPEN')
        b.command('OPEN',300)
        r=b.advance(400,trip=False,close_permitted=True)
        self.assertEqual(r['position'],'OPEN');self.assertEqual(r['protectionSeriesContact'],'OPEN')
        with self.assertRaises(ValueError):b.command('CLOSE',400)

    def test_stuck_contact_is_not_reported_as_successful_open(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        b.advance(200,trip=False,close_permitted=True);b.command('OPEN',200)
        self.assertEqual(b.advance(300,trip=False,close_permitted=False,fault='STUCK_CLOSED')['position'],'CLOSED')

    def test_stuck_open_contact_never_reports_close(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        self.assertEqual(b.advance(200,trip=False,close_permitted=True,fault='STUCK_OPEN')['position'],'OPEN')

    def test_repeated_intent_does_not_postpone_due_time(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        b.advance(150,trip=False,close_permitted=True);b.command('CLOSE',150)
        self.assertEqual(b.advance(200,trip=False,close_permitted=True)['position'],'CLOSED')

    def test_open_intent_cancels_pending_close(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True);b.command('CLOSE',100)
        b.command('OPEN',100)
        self.assertEqual(b.advance(200,trip=False,close_permitted=True)['position'],'OPEN')

    def test_no_retroactive_command_or_keep_closed_as_close(self):
        b=SimulatedPccBreaker();b.advance(100,trip=False,close_permitted=True)
        with self.assertRaises(ValueError):b.command('CLOSE',50)
        with self.assertRaises(ValueError):b.command('KEEP_CLOSED',100)
        with self.assertRaises(ValueError):b.advance(100,trip=False,close_permitted=True)


if __name__ == '__main__':unittest.main()
