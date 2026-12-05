import unittest
from native_boundary_timing import span
from run_shared_voter_control import TracedNativeMember
from test_role_separated_native import Member

class TimingTests(unittest.TestCase):
    def test_failed_span_is_retained_without_suppressing_exception(self):
        events=[]
        with self.assertRaisesRegex(ValueError,'native refused'):
            with span(events,'native'):raise ValueError('native refused')
        self.assertFalse(events[0]['completed'])
        self.assertGreaterEqual(events[0]['finishedMonotonicNs'],events[0]['startedMonotonicNs'])

    def test_native_trace_preserves_result_and_bounds_delivery_age(self):
        trace=[];member=Member();wrapped=TracedNativeMember('test',member,trace)
        delivered=wrapped.deliver([1],0,0,1000);attempt=wrapped.attempt_simulation()
        self.assertEqual(delivered,member.result);self.assertEqual(attempt,member.result)
        self.assertGreaterEqual(trace[-1]['qualificationAgeLowerMs'],0)
        self.assertGreaterEqual(trace[-1]['qualificationAgeUpperMs'],trace[-1]['qualificationAgeLowerMs'])
        self.assertEqual(member.calls,['deliver','attempt'])
