import tempfile,unittest
from pathlib import Path
from process_crash_boundaries import run_case
class ProcessCrashTests(unittest.TestCase):
    def test_actual_precommit_process_exit_rolls_back_and_quarantines(self):
        with tempfile.TemporaryDirectory() as directory:
            result=run_case(Path(directory)/'before','before-commit')
            self.assertEqual(result['writerExitCode'],77);self.assertTrue(result['checkpoint']['authorityFenceHeld'])
            self.assertEqual(result['reconciliation']['classification'],'NO_COMMITTED_PLANT_EFFECT')
            self.assertEqual(result['reconciliation']['committedEventCount'],0)
            self.assertTrue(result['ownerActiveAfterDeathBeforeQuarantine']);self.assertFalse(result['reconciliation']['ownerActive'])
            self.assertFalse(result['reconciliation']['reconciliationExecutedStep'])
    def test_spawn_failure_still_quarantines_the_reserved_owner(self):
        from unittest.mock import patch
        import json,sqlite3
        from writer_authority import WriterAuthority
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'failed'
            with patch('process_crash_boundaries.spawn_writer',side_effect=OSError('owned test spawn failure')):
                with self.assertRaises(OSError):run_case(root,'before-commit')
            with sqlite3.connect(root/'authority/writers.sqlite3') as connection:
                authority_id=connection.execute('SELECT authority FROM meta').fetchone()[0]
                identity,scope=connection.execute('SELECT id,scope FROM enrollments').fetchone()
            self.assertFalse(WriterAuthority(root/'authority',authority_id).is_active(identity,json.loads(scope)))

    def test_committed_process_exit_keeps_pending_without_reexecution_or_ack(self):
        with tempfile.TemporaryDirectory() as directory:
            result=run_case(Path(directory)/'after','after-commit-before-ack')
            self.assertEqual(result['writerExitCode'],78)
            self.assertEqual(result['reconciliation']['classification'],'COMMITTED_UNACKNOWLEDGED_QUARANTINED')
            self.assertEqual(result['reconciliation']['committedEventCount'],1)
            self.assertEqual(result['reconciliation']['intent']['state'],'PENDING')
            self.assertFalse(result['reconciliation']['reconciliationExecutedStep'])
            self.assertFalse(result['reconciliation']['acknowledgementWritten'])
            self.assertEqual([e['event'] for e in result['checkpoint']['transactionAudit']],['BEGIN','CANDIDATE_UPDATED','COMMITTED'])

    def test_unknown_mode_refuses_before_fixture_creation(self):
        with self.assertRaises(ValueError):run_case(None,'invented')
if __name__=='__main__':unittest.main()
