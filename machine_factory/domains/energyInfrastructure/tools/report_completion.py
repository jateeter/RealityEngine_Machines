#!/usr/bin/env python3
"""Dependency/coverage diagnostics for EI01–EI24, never an admission verifier."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGS = ['asset-class-catalog.json', 'device-class-catalog.json',
            'threat-class-catalog.json', 'taxii-resource-catalog.json']


def report(root=ROOT):
    def read(rel):
        return json.loads((root / rel).read_text())
    issues = read('acceptance/issues.json')['issues']
    plan = read('acceptance/completion-workplan.json')
    if plan.get('integrationAuthorityPolicy') != 'assets/fsgim-authority-policy.json':
        raise ValueError('Completion workplan lost the owner-selected FSGIM authority policy')
    specs = {i['id']: i for i in issues}
    expected_issues = {f'EI{n:02}' for n in range(1, 25)}
    expected_cases = {f'AC{n:02}' for n in range(1, 44)}
    release = plan['releaseScopeObservation']
    if (plan['targetReleaseMilestone'] != 'release-v0.0.4'
            or release['excludedReleaseMilestone'] != 'release-v0.0.3'
            or set(release['movedIssueNumbers']) != {264, *range(268, 289)}
            or release['completedIssueNumbersRetainedOnPreviousMilestone'] != [265, 266, 267]
            or release['packageVersionRenumberingApproved'] is not False
            or plan['targetDomainVersion'] != '0.0.3'):
        raise ValueError('Release scope observation or separate package version changed')
    rows = plan['workstreams']
    if len(rows) != 24 or {r['issueId'] for r in rows} != expected_issues:
        raise ValueError('Completion plan must cover each of EI01–EI24 exactly once')
    if set(specs) != expected_issues:
        raise ValueError('Issue specification coverage mismatch')
    ordered = [i for group in plan['executionOrder'] for i in group]
    pending = expected_issues - set(plan['issueStateObservation']['closedIssueIds'])
    if len(ordered) != len(pending) or set(ordered) != pending:
        raise ValueError('Execution order must cover all pending issues exactly once')
    resolved = expected_issues - pending
    for issue_id in ordered:
        if not set(specs[issue_id]['dependsOn']) <= resolved:
            raise ValueError('Execution order violates issue dependencies: ' + issue_id)
        resolved.add(issue_id)
    if len(plan['completionPolicy']['requiredCaseIds']) != 43 or set(plan['completionPolicy']['requiredCaseIds']) != expected_cases:
        raise ValueError('Completion policy dropped required acceptance cases')
    policy = plan['completionPolicy']
    if any(policy.get(k) is not True for k in ['allRequiredHardwareSimulated', 'genericTemplatesAllowedInAllCases', 'independentReviewRequired']) or policy.get('scopeReductionOrSkippedRequiredCasesAllowed') is not False:
        raise ValueError('Completion policy weakened the owner acceptance scope')
    for row in rows:
        original = specs[row['issueId']]
        milestone = plan['targetReleaseMilestone'] if row['issueId'] in pending else release['excludedReleaseMilestone']
        if row['observedMilestone'] != milestone:
            raise ValueError('Dated release milestone assignment mismatch: ' + row['issueId'])
        for field in ['issueNumber', 'issueURL', 'dependsOn']:
            if row[field] != original[field]:
                raise ValueError('Completion plan changed issue identity/dependencies')
        if row['observedIssueState'] != ('open' if row['issueId'] in pending else 'closed'):
            raise ValueError('Inconsistent dated issue-state observation')
    standards = read('standards-inventory.json')['standards']
    standard_ids = {s['id'] for s in standards}
    coverage = read('acceptance/coverage-requirements.json')
    standards_coverage = coverage['standardClassCoverage']
    if len(standards_coverage) != len(standard_ids) or {r['standardId'] for r in standards_coverage} != standard_ids:
        raise ValueError('Missing/duplicate standard coverage obligations')
    cases = read('acceptance/cases.json')['cases']
    if len(cases) != 43 or {c['id'] for c in cases} != expected_cases:
        raise ValueError('Acceptance case coverage mismatch')
    hardware = coverage['hardwareCoverage']
    if len(hardware) != 43 or {r['caseId'] for r in hardware} != expected_cases:
        raise ValueError('Simulated hardware coverage dropped a case')
    counts = {}
    for name in CATALOGS:
        catalog = read('assets/' + name)
        rows_here = catalog['templates']
        ids = [t['templateId'] for t in rows_here]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate source template identity')
        if any(t['standardId'] not in standard_ids for t in rows_here):
            raise ValueError('Orphan standard template')
        counts[name] = len(rows_here)
    templates = read('assets/asset-class-catalog.json')
    roles = read('examples/reference-microgrids.json')['assetRoles']
    role_templates = templates['genericRoleTemplates']
    if len(role_templates) != len(roles) or {t['referenceRoleId'] for t in role_templates} != {r['id'] for r in roles}:
        raise ValueError('Missing/duplicate reference role template')
    return {'verificationType': 'EI_COMPLETION_DIAGNOSTICS_NOT_ADMISSION',
            'planIntegrity': 'PASS', 'targetReleaseMilestone': plan['targetReleaseMilestone'],
            'plannedDomainVersion': plan['targetDomainVersion'], 'issueStateObservedAt': plan['issueStateObservation']['at'],
            'closedIssueIdsAtObservation': sorted(expected_issues - pending),
            'openIssueIdsAtObservation': sorted(pending), 'nextCriticalIssueId': ordered[0] if ordered else None,
            'standardCount': len(standard_ids), 'sourceTemplateCounts': counts,
            'normativeReviewPendingStandardIds': sorted(r['standardId'] for r in standards_coverage if not r.get('fulfillmentReceipt')),
            'caseStatusBasis': 'ORIGINAL_PLANNING_BASELINE_SEE_ACCEPTANCE_EXECUTION_RECORDS',
            'unrunCaseIds': sorted(c['id'] for c in cases if c['status'] == 'NOT_RUN'),
            'hardwareCoveragePendingCaseIds': sorted(r['caseId'] for r in hardware if not r.get('fulfillmentReceipt')),
            'unboundRoleTemplateIds': sorted(t['templateId'] for t in role_templates if not t.get('simulatorVersion')),
            'officialFsgimModelState': read('assets/fsgim-source-receipt.json')['officialModelArchive']['state'],
            'authenticAdmissionVerified': False,
            'limitation': 'Dated forge states and source catalogs are diagnostics. Only the official tested-head admission workflow can verify acceptance; this report grants no authority.'}


def check(root):
    try:
        report(root)
        return []
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [str(e)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    a = p.parse_args()
    try:
        print(json.dumps(report(a.root), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({'planIntegrity': 'FAIL', 'error': str(e), 'authenticAdmissionVerified': False}))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
