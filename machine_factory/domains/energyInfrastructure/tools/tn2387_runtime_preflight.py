"""Read-only validation of a captured runtime contract; never executes a run."""
import json
import sys


def assess(snapshot):
    failures = []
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
    for name in ('sourceCommits', 'corpusHash', 'imageDigests', 'configurationHash',
                 'addressLayoutHash', 'sourceCohortHash', 'testHarnessHash',
                 'memoryBudgetBytes', 'retentionLimits', 'windowReceipt',
                 'identityEpochEvidence'):
        if not snapshot.get(name):
            failures.append('MISSING_' + name)
    return {'status': 'PREFLIGHT_INPUTS_PRESENT_NOT_EXECUTION_QUALIFICATION' if not failures
            else 'NOT_READY', 'failures': failures, 'executionQualified': False}


if __name__ == '__main__':
    result = assess(json.load(open(sys.argv[1])))
    print(json.dumps(result, indent=2))
    sys.exit(1 if result['failures'] else 0)
