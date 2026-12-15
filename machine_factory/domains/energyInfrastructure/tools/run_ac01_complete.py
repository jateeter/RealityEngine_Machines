#!/usr/bin/env python3
"""Separate reviewed complete nominal runner; blocked by default, never admission."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time
from ac01_review_overlay import ROOT, build_overlay
from ac01_complete_review import execution_contract, verify_execution_review, digest
from ac01_complete_execution import execute_native
from ac01_complete_validation import validate_native_bundle
from run_authenticated_joint import arguments


def private_json(path, limit=1048576):
    path = Path(path)
    if path.is_symlink():raise ValueError('Original private review file required')
    stat = path.stat()
    if not path.is_file() or stat.st_uid != os.getuid() or stat.st_mode & 0o077 or stat.st_size > limit:
        raise ValueError('Bounded owner-private review file required')
    return json.loads(path.read_text())


def write_new(path, value):
    path = Path(path).absolute()
    if path.resolve().is_relative_to(ROOT.parents[2]):raise ValueError('Private output outside source required')
    if any((p/'.git').exists() for p in path.resolve().parents):
        raise ValueError('Private output must be outside every source checkout')
    with os.fdopen(os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600), 'w') as stream:
        json.dump(value, stream, indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())


def blocked_preflight():
    overlay = build_overlay()
    return {'kind': 'AC01_COMPLETE_PREFLIGHT', 'executionStatus': 'BLOCKED_NOT_EXECUTED',
            'blockers': ['EXACT_SIGNED_EXECUTION_REVIEW_AND_RUNTIME_INPUTS_REQUIRED'],
            'pendingParentReviews': overlay['pendingParentReviews'],
            'overlaySHA256': overlay['overlaySHA256'], 'adapterCalls': 0, 'nativeWorkersStarted': 0,
            'completeCaseExecuted': False, 'caseBaselineUpdated': False, 'domainAdmission': False}


def execute(args):
    contract, overlay = execution_contract(args)
    contract_sha = digest(contract)
    def guard():
        current, view = execution_contract(args)
        if digest(current) != contract_sha or view != overlay:
            raise ValueError('Execution input/review scope changed; no continuation')
        return verify_execution_review(current, view, private_json(args.review_decision),
            private_json(args.review_policy), openssl=args.openssl,
            rehearsal=args.qualification_rehearsal)
    admission = guard()  # no build, PKI, work directory or dispatch before admission
    if args.validate_only:
        bundle = private_json(args.work_dir/'ac01-complete-native-observations.json', 33554432)
    else:
        bundle = execute_native(args, admission, guard)
    # Inspect after a lost response; never execute a command to validate it.
    if guard() != admission:raise ValueError('Original review changed before final validation')
    validation = validate_native_bundle(bundle, args, admission, openssl=args.openssl)
    if guard() != admission:raise ValueError('Review expired/revoked during validation')
    rehearsal = args.qualification_rehearsal
    if not rehearsal and any(r['status']!='OBSERVED_PASS_REVIEWED_SIMULATION' for r in validation['criteria']):
        raise ValueError('Every complete-case criterion requires genuine scoped review and observed evidence')
    report = {'kind': 'AC01_REVIEWED_COMPLETE_NOMINAL_SIMULATION_RESULT',
              'executionStatus': 'QUALIFICATION_REHEARSAL_COMPLETE' if rehearsal else 'EXECUTED_COMPLETE_SIMULATION_PASS',
              'executionId': contract['executionId'], 'contractSHA256': contract_sha,
              'contract': contract, 'admission': admission, 'validation': validation,
              'nativeBundleSHA256': digest(bundle), 'completedAtMs': int(time.time()*1000),
              'completeWorkflowObserved': True, 'completeCaseExecuted': not rehearsal,
              'validationOnly': args.validate_only, 'adapterCallsThisInvocation': 0 if args.validate_only else 5,
              'qualificationFixture': rehearsal, 'caseAccepted': False, 'caseBaselineUpdated': False,
              'completeAcceptancePassesAdded': 0, 'commandRetried': False,
              'independentCertification': False, 'domainAdmission': False}
    if not args.validate_only:write_new(args.work_dir/'ac01-complete-result.json', report)
    return report


def main():
    if sys.argv[1:] == ['--preflight']:
        print(json.dumps(blocked_preflight(), indent=2));return 2
    parser = arguments()
    parser.description = __doc__
    parser.add_argument('--execution-id', required=True, help='Original UUID bound to the reviewed private work directory')
    parser.add_argument('--review-decision', type=Path)
    parser.add_argument('--review-policy', type=Path)
    parser.add_argument('--openssl', default=shutil.which('openssl'))
    parser.add_argument('--prepare-review-contract', type=Path)
    parser.add_argument('--qualification-rehearsal', action='store_true')
    parser.add_argument('--validate-only', action='store_true', help='Read existing native observations; never dispatch')
    args = parser.parse_args()
    if args.prepare_review_contract:
        contract, overlay = execution_contract(args)
        write_new(args.prepare_review_contract, {'contract': contract, 'contractSHA256': digest(contract),
                  'overlay': overlay, 'executionAuthorized': False})
        print(json.dumps({'executionStatus': 'REVIEW_CONTRACT_PREPARED_NOT_AUTHORIZED', 'contractSHA256': digest(contract)}));return 2
    if not args.review_decision or not args.review_policy or not args.openssl:
        parser.error('Execution requires original private --review-decision, --review-policy and --openssl')
    try:result = execute(args)
    except BaseException as error:
        # Native driver retains its detailed private failure; this reports no pass.
        print(json.dumps({'executionStatus': 'COMPLETE_EXECUTION_REFUSED_OR_FAILED',
              'errorType': type(error).__name__, 'error': str(error), 'completeCaseExecuted': False,
              'caseBaselineUpdated': False, 'commandRetried': False, 'domainAdmission': False}), file=sys.stderr)
        return 1
    print(json.dumps({k: result[k] for k in ('executionStatus', 'completeWorkflowObserved', 'completeCaseExecuted', 'qualificationFixture', 'caseAccepted', 'domainAdmission')}))
    return 2 if args.qualification_rehearsal else 0


if __name__ == '__main__':raise SystemExit(main())
