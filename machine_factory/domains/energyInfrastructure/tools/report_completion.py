#!/usr/bin/env python3
"""Dependency/coverage diagnostics for EI01–EI24, never an admission verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOGS = ['asset-class-catalog.json', 'device-class-catalog.json',
            'threat-class-catalog.json', 'taxii-resource-catalog.json']


def execution_history(root, expected_cases):
    index=json.loads((root/'acceptance/execution-history.json').read_text())
    if index.get('kind')!='CANDIDATE_EXECUTION_INDEX_NOT_ADMISSION' or index.get('authenticAdmissionVerified') is not False or not isinstance(index.get('entries'),list) or not index['entries']:
        raise ValueError('Candidate execution history must not grant admission')
    ids=set();records=[];historical_failures=set()
    statuses=['EXECUTED_PASS_PENDING_REVIEW','EXECUTED_FAIL','BLOCKED_NOT_EXECUTED']
    for entry in index['entries']:
        if not isinstance(entry.get('id'),str) or entry['id'] in ids:
            raise ValueError('Duplicate/invalid execution identity')
        ids.add(entry['id']);relative=entry['path'];path=(root/relative).resolve()
        if not relative.startswith('acceptance/') or not path.is_relative_to((root/'acceptance').resolve()):
            raise ValueError('Execution history path escaped acceptance directory')
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('Execution record hash mismatch')
        data=json.loads(raw);rows=data['cases']
        if len(rows)!=43 or {r['caseId'] for r in rows}!=expected_cases or any(r['executionStatus'] not in statuses for r in rows):
            raise ValueError('Execution record dropped/duplicated a required case or invented status')
        counts={s:sum(r['executionStatus']==s for r in rows) for s in statuses}
        if data['counts']!=counts or any(type(v) is not int for v in data['counts'].values()) or not re.fullmatch('[0-9a-f]{40}',data['sourceCommit']):
            raise ValueError('Execution count/source commitment mismatch')
        if any(data.get(k) is not False for k in ['admissionVerified','caseBaselineUpdated','physicalCertification']) or data.get('operatingControl')!='DENY':
            raise ValueError('Candidate execution attempted to grant acceptance/control')
        historical_failures.update(r['caseId'] for r in rows if r['executionStatus']=='EXECUTED_FAIL')
        records.append({'id':entry['id'],'path':relative,'sourceCommit':data['sourceCommit'],'counts':counts,
                        'pendingReviewCaseIds':sorted(r['caseId'] for r in rows if r['executionStatus']==statuses[0]),
                        'failedCaseIds':sorted(r['caseId'] for r in rows if r['executionStatus']==statuses[1]),
                        'blockedCaseIds':sorted(r['caseId'] for r in rows if r['executionStatus']==statuses[2])})
    if index['latestEntryId']!=records[-1]['id']:raise ValueError('Explicit execution order/latest identity mismatch')
    return {'integrity':'PASS_NOT_AUTHENTICATED_ADMISSION','latest':records[-1],
            'historicalFailedCaseIds':sorted(historical_failures),'recordCount':len(records),
            'authenticAdmissionVerified':False}


def report(root=ROOT):
    def read(rel):
        return json.loads((root / rel).read_text())
    supplement=read('assets/specialist-integration-compliance.json')
    cert=supplement['certification']
    if (supplement['baseCompliancePolicy']!='standards-compliance.json'
            or cert['requiredForCompletion'] is not True
            or cert['selectedAssuranceClass']!='INDEPENDENT_ORGANIZATIONAL'
            or cert['selfCertificationAllowed'] is not False
            or supplement['certificateIssued'] is not False
            or supplement['domainAdmission'] is not False):
        raise ValueError('Specialist compliance supplement changed without qualification')
    certification_policy=read('acceptance/specialist-certification-policy.json')
    if (certification_policy.get('requiredForCompletion') is not True
            or certification_policy.get('acceptedAssuranceClasses')!=['INDEPENDENT_ORGANIZATIONAL']
            or certification_policy.get('testCredentialsAcceptedForRelease') is not False):
        raise ValueError('Owner-required independent specialist certification policy changed')
    # This diagnostic never authenticates a certificate from a metadata status.
    # The independent signed-certificate verifier is a separate required gate.
    certification={'requiredForCompletion':True,'verified':False,
                   'status':'INCOMPLETE_INDEPENDENT_CERTIFICATION_NOT_VERIFIED',
                   'policy':'acceptance/specialist-certification-policy.json',
                   'verifier':'tools/specialist_certification.py'}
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
    executions=execution_history(root,expected_cases)
    from report_acceptance_gaps import report as reconcile_evidence
    reconciliation=reconcile_evidence(root)
    return {'verificationType': 'EI_COMPLETION_DIAGNOSTICS_NOT_ADMISSION',
            'planIntegrity': 'PASS', 'targetReleaseMilestone': plan['targetReleaseMilestone'],
            'plannedDomainVersion': plan['targetDomainVersion'], 'issueStateObservedAt': plan['issueStateObservation']['at'],
            'closedIssueIdsAtObservation': sorted(expected_issues - pending),
            'openIssueIdsAtObservation': sorted(pending), 'nextCriticalIssueId': ordered[0] if ordered else None,
            'standardCount': len(standard_ids), 'sourceTemplateCounts': counts,
            'normativeReviewPendingStandardIds': sorted(r['standardId'] for r in standards_coverage if not r.get('fulfillmentReceipt')),
            'caseStatusBasis': 'CANDIDATE_EXECUTION_HISTORY_WITH_SEPARATE_ORIGINAL_ADMISSION_BASELINE',
            'planningBaselineNotRunCaseIds': sorted(c['id'] for c in cases if c['status'] == 'NOT_RUN'),
            'unrunCaseIds': executions['latest']['blockedCaseIds'],
            'unrunCaseIdsMeaning':'LATEST_CANDIDATE_CASES_WITHOUT_EXECUTION_NOT_ADMISSION_STATUS',
            'candidateExecutionHistory':executions,
            'hardwareCoveragePendingCaseIds': sorted(r['caseId'] for r in hardware if not r.get('fulfillmentReceipt')),
            'unboundRoleTemplateIds': sorted(t['templateId'] for t in role_templates if not t.get('simulatorVersion')),
            'officialFsgimModelState': read('assets/fsgim-source-receipt.json')['officialModelArchive']['state'],
            'evidenceReconciliation':{
                'path':'acceptance/evidence-reconciliation.json','integrity':reconciliation['integrity'],
                'issueObservationClientDate':reconciliation['issueObservationClientDate'],
                'observedClosedIssueIds':reconciliation['observedClosedIssueIds'],
                'observedOpenIssueIds':reconciliation['observedOpenIssueIds'],
                'candidateCounts':reconciliation['candidateCounts'],
                'additionalCompleteCasePassesFromSupportingProbes':0,
                'independentlyAdmittedCaseCount':0,
                'formalDependencyRoot':reconciliation['formalDependencyRoot'],
                'immediateExecutableNextStep':reconciliation['immediateExecutableNextStep'],
                'localEvidence':reconciliation['localEvidence']},
            'specialistCertification':certification,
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
