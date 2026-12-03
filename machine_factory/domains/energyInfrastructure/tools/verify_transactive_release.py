#!/usr/bin/env python3
"""Validate the transactive release baseline without granting admission."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    try:
        def read(path):
            return json.loads((root / path).read_text())
        profile = read('assets/cts-integration-profile.json')
        plan = read('acceptance/transactive-release-workplan.json')
        sources = read('assets/transactive-source-baseline.json')
        parent = read('acceptance/completion-workplan.json')
        require(plan['targetReleaseMilestone'] == parent['targetReleaseMilestone'] == 'release-v0.0.4',
                'Transactive addition release milestone differs from owner scope')
        require(plan['referenceExecutionPolicy']['requiredForTargetRelease'] is False,
                'Deferred reference became a target-release gate')
        expected_cases = {f'AC{i:02}' for i in range(1, 44)}
        require(set(profile['completion']['caseIds']) == expected_cases and len(profile['completion']['caseIds']) == 43,
                'Transactive profile dropped or duplicated required acceptance cases')
        require(profile['completion']['requiredHardware'] == 'SIMULATED' and profile['completion']['genericTemplatesAllowed'] is True
                and profile['completion']['liveFinancialExecution'] is False, 'Transactive release changed owner scope')
        require(profile['binding']['standardizedByOasis'] is False and profile['binding']['kind'] == 'PROJECT_DEFINED_JSON_HTTPS',
                'Project binding misrepresented or changed')
        require(len(profile['conformanceDeclarations']) == 13 and {d['id'] for d in profile['conformanceDeclarations']} ==
                {f'CTS-14.2-{i:02}' for i in range(1, 14)}, 'CTS declarations missing or duplicated')
        require({'Tender', 'Transaction', 'Position', 'Delivery'} <= set(profile['ctsFacets']), 'Required release facets missing')
        require(profile['transactionPolicy']['finalizedTransactionsImmutable'] is True and
                profile['transactionPolicy']['corrections'] == 'LINKED_COMPENSATION', 'Transaction correction boundary changed')
        require(profile['middleware']['runtime'] == 'REALITYENGINE_WITH_VERSIONED_SIMULATED_PEERS' and
                profile['middleware']['referenceExecutionRequiredForV003'] is False, 'Owner reference deferral changed')
        require(plan['referenceExecutionPolicy']['requiredForV003'] is False, 'Deferred reference became a release gate')
        require('all 43 integrated cases' in plan['referenceExecutionPolicy']['retainedRequirements'], 'Deferral weakened acceptance')
        require(parent.get('transactiveAdditionWorkplan') == 'acceptance/transactive-release-workplan.json', 'Parent workplan lost addition')
        require(plan['parent'] == 'acceptance/completion-workplan.json', 'Release plan lost original acceptance parent')
        stages = plan['stages']
        require(len(stages) == 9 and {s['id'] for s in stages} == {f'R{i:02}' for i in range(1, 10)}, 'Missing or duplicate release stage')
        seen = set()
        issues = set()
        for s in stages:
            require(set(s['dependsOn']) <= seen, 'Release dependency missing, cyclic or out of order: ' + s['id'])
            require(bool(s['requiredEvidence']), 'Empty release evidence requirements')
            issues.update(s['issueIds'])
            seen.add(s['id'])
        require(issues == {f'EI{i:02}' for i in range(4, 25)}, 'Release workplan lost EI04-EI24 coverage')
        for row in parent['workstreams']:
            require(row.get('transactiveStageIds') == [s['id'] for s in stages if row['issueId'] in s['issueIds']],
                    'Parent issue/stage crosswalk drift: ' + row['issueId'])
        by_id = {s['id']: s for s in stages}
        require('R03' in by_id['R06']['dependsOn'], 'Execution path bypasses native expiry gate')
        require('R08' in by_id['R09']['dependsOn'], 'Release bypasses integrated acceptance')
        require({g['id'] for g in plan['externalGates']} == {'RC5_CLEAN_INSTALL', 'INDEPENDENT_REVIEW'}, 'External release gate missing')
        require(len(sources['sources']) == 4 and len({s['id'] for s in sources['sources']}) == 4, 'Source receipt coverage mismatch')
        for source in sources['sources']:
            require(len(source['sha256']) == 64 and all(c in '0123456789abcdef' for c in source['sha256']), 'Malformed source digest')
            require(source['bytes'] > 0 and source['sourceURL'].startswith('https://'), 'Invalid source receipt')
        require(sources['ctsVersionCrosswalk']['target'] == 'CS01', 'CTS target changed')
        build = read('assets/nist-reference-build.json')
        require(build['reference']['commit'] == 'fcf736dcbdb93fe63fc61a0a97c198f48db9f76e', 'Reference source pin changed without requalification')
        require(build['requiredForV003'] is False and build['fallback'] == 'REFERENCE_OPTIONAL_NOT_RELEASE_GATE', 'Reference deferral receipt mismatch')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(str(exc))
    return errors


if __name__ == '__main__':
    errors = check()
    print(json.dumps({'result': 'FAIL' if errors else 'PASS', 'errors': errors,
                      'verificationType': 'TRANSACTIVE_BASELINE_INTEGRITY_ONLY', 'domainAdmitted': False}, indent=2))
    raise SystemExit(bool(errors))
