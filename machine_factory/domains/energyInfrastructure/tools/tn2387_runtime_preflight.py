"""Read-only structural and file-integrity checks; never grants execution authority."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re


def assess(snapshot, root=None):
    failures = []
    if not isinstance(snapshot, dict):
        return {'status': 'NOT_READY', 'failures': ['OBJECT_REQUIRED'], 'executionQualified': False}
    if snapshot.get('targetRelease') != 'V0.0.4':
        failures.append('TARGET_RELEASE')
    if snapshot.get('freePorts') is not True:
        failures.append('FREE_PORTS')
    required = snapshot.get('requiredSpan')
    if type(required) is not int or required <= 0:
        failures.append('REQUIRED_SPAN')
    else:
        for name in ('reCapacity', 'peCapacity'):
            value = snapshot.get(name)
            if type(value) is not int or value < required:
                failures.append(name.upper())
    for name in ('corpusHash', 'configurationHash', 'addressLayoutHash',
                 'sourceCohortHash', 'testHarnessHash'):
        if not isinstance(snapshot.get(name), str) or not re.fullmatch('[0-9a-f]{64}', snapshot[name]):
            failures.append('INVALID_' + name)
    for name, pattern in (('sourceCommits', '[0-9a-f]{40}'), ('imageDigests', 'sha256:[0-9a-f]{64}')):
        values = snapshot.get(name)
        if (not isinstance(values, dict) or not values or
                any(not isinstance(k, str) or not k or not isinstance(v, str) or
                    not re.fullmatch(pattern, v) for k, v in values.items())):
            failures.append('INVALID_' + name)
    memory = snapshot.get('memoryBudgetBytes')
    if type(memory) is not int or memory <= 0:
        failures.append('INVALID_memoryBudgetBytes')
    retention = snapshot.get('retentionLimits')
    if (not isinstance(retention, dict) or not retention or
            any(type(v) is not int or not 1 <= v <= 4096 for v in retention.values())):
        failures.append('INVALID_retentionLimits')
    for name, keys in (('windowReceipt', ('windowId', 'principal', 'startsAt', 'endsAt', 'evidenceSHA256')),
                       ('identityEpochEvidence', ('instanceId', 'epoch', 'cohortSHA256', 'evidenceSHA256'))):
        value = snapshot.get(name)
        if not isinstance(value, dict) or any(not isinstance(value.get(k), str) or not value[k] for k in keys):
            failures.append('INVALID_' + name)
        elif not re.fullmatch('[0-9a-f]{64}', value['evidenceSHA256']):
            failures.append('INVALID_' + name + '_DIGEST')
    window = snapshot.get('windowReceipt')
    if isinstance(window, dict):
        try:
            start = datetime.datetime.fromisoformat(window['startsAt'].replace('Z', '+00:00'))
            end = datetime.datetime.fromisoformat(window['endsAt'].replace('Z', '+00:00'))
            if start.utcoffset() is None or end.utcoffset() is None or start >= end:
                raise ValueError('Invalid window')
        except (KeyError, AttributeError, TypeError, ValueError):
            failures.append('INVALID_WINDOW_INTERVAL')
    identity = snapshot.get('identityEpochEvidence')
    if isinstance(identity, dict) and identity.get('cohortSHA256') != snapshot.get('sourceCohortHash'):
        failures.append('IDENTITY_COHORT_MISMATCH')
    for name in ('configurationApplied', 'resourceBudgetAppliedOrQualified'):
        if snapshot.get(name) is not True:
            failures.append('UNCONFIRMED_' + name)
    if snapshot.get('payloadSelectionStatus') != 'PINNED_REVIEWED':
        failures.append('PAYLOAD_SELECTION_UNREVIEWED')
    artifacts = snapshot.get('artifacts')
    if not isinstance(artifacts, list) or not artifacts:
        failures.append('ARTIFACTS_REQUIRED')
    else:
        seen = set()
        for item in artifacts:
            if not isinstance(item, dict):
                failures.append('INVALID_ARTIFACT'); continue
            rel, expected = item.get('path'), item.get('sha256')
            if (not isinstance(rel, str) or not rel or '\\' in rel or
                    PurePosixPath(rel).is_absolute() or
                    any(p in ('..', '.git') for p in PurePosixPath(rel).parts) or
                    PurePosixPath(rel).as_posix() != rel or rel in seen):
                failures.append('UNSAFE_OR_DUPLICATE_ARTIFACT'); continue
            seen.add(rel)
            if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
                failures.append('INVALID_ARTIFACT_HASH'); continue
            if root is None:
                failures.append('ARTIFACT_ROOT_REQUIRED'); continue
            base = Path(root).resolve()
            path = base / rel
            if (not path.is_file() or not path.resolve().is_relative_to(base) or
                    any((base / Path(*PurePosixPath(rel).parts[:i])).is_symlink()
                        for i in range(1, len(PurePosixPath(rel).parts) + 1))):
                failures.append('MISSING_OR_LINKED_ARTIFACT'); continue
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                failures.append('ARTIFACT_HASH_MISMATCH')
    return {'status': 'CAPTURE_STRUCTURALLY_VALID_REQUIRES_AUTHENTICATED_REVIEW' if not failures
            else 'NOT_READY', 'failures': failures, 'executionQualified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--root', type=Path)
    args = parser.parse_args()
    result = assess(json.loads(args.snapshot.read_text()), args.root)
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if result['failures'] else 0)
