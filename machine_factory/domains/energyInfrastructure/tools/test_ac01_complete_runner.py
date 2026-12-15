"""Admission/refusal tests; no native success is fabricated by these fixtures."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from ac01_dispatch import criterion_report
from ac01_complete_validation import validate_native_bundle, criterion_results
from run_ac01_complete import blocked_preflight, execute, private_json, write_new


class CompleteRunnerTests(unittest.TestCase):
    def test_default_preflight_never_grants_execution(self):
        v=blocked_preflight()
        self.assertEqual(v['executionStatus'],'BLOCKED_NOT_EXECUTED')
        self.assertEqual(v['adapterCalls'],0);self.assertEqual(v['nativeWorkersStarted'],0)
        self.assertFalse(v['completeCaseExecuted']);self.assertEqual(len(v['pendingParentReviews']),7)

    def fixture(self, root):
        decision=root/'decision.json';policy=root/'policy.json'
        for p in (decision,policy):p.write_text('{}');p.chmod(0o600)
        args=SimpleNamespace(review_decision=decision,review_policy=policy,qualification_rehearsal=False,
                             openssl='openssl',validate_only=False,work_dir=root/'never-created')
        return args, {'runtimeInputs':{},'overlaySHA256':'a'*64}, {'overlaySHA256':'a'*64}

    def test_no_build_or_dispatch_before_valid_review(self):
        with tempfile.TemporaryDirectory() as directory:
            args,contract,overlay=self.fixture(Path(directory))
            with patch('run_ac01_complete.execution_contract',return_value=(contract,overlay)),patch('run_ac01_complete.execute_native') as native:
                with self.assertRaises(ValueError):execute(args)
                native.assert_not_called();self.assertFalse(args.work_dir.exists())

    def test_changed_inputs_between_preflight_and_use_never_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            args,contract,overlay=self.fixture(Path(directory))
            with patch('run_ac01_complete.execution_contract',side_effect=[(contract,overlay),({**contract,'changed':True},overlay)]),patch('run_ac01_complete.execute_native') as native:
                with self.assertRaises(ValueError):execute(args)
                native.assert_not_called()

    def test_model_or_public_review_file_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'public.json';p.write_text('{}');p.chmod(0o644)
            with self.assertRaises(ValueError):private_json(p)
            p.chmod(0o600);link=p.with_suffix('.link');link.symlink_to(p)
            with self.assertRaises(ValueError):private_json(link)

    def test_output_is_private_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'result.json';write_new(p,{'fixture':True})
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):write_new(p,{'fixture':False})
            self.assertEqual(private_json(p),{'fixture':True})

    def test_partial_report_flags_cannot_promote_to_complete(self):
        value=criterion_report(True);value['completeCaseExecuted']=True
        value['executionStatus']='EXECUTED_COMPLETE_SIMULATION_PASS'
        for row in value['criteria']:row['status']='PASS'
        with self.assertRaises(ValueError):validate_native_bundle(value,None,{},openssl='openssl')

    def test_raw_bundle_bound_is_distinct_from_review_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'raw.json';p.write_text(json.dumps({'fixture':'a'*1100000}));p.chmod(0o600)
            with self.assertRaises(ValueError):private_json(p)
            self.assertIn('fixture',private_json(p,33554432))

    def test_fixture_criterion_never_claims_actual_engineering_approval(self):
        rows=criterion_results({'qualificationFixture':True})
        self.assertEqual(next(r['status'] for r in rows if r['id']=='PRE03'),'FIXTURE_REVIEW_ONLY_NOT_APPROVED')
        self.assertFalse(any(r['status']=='OBSERVED_PASS_REVIEWED_SIMULATION' for r in rows))
        self.assertTrue(all(r['status']=='OBSERVED_PASS_REVIEWED_SIMULATION' for r in criterion_results({'qualificationFixture':False})))
        with self.assertRaises(ValueError):criterion_results({})


if __name__=='__main__':unittest.main()
