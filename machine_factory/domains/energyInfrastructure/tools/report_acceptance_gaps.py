#!/usr/bin/env python3
"""Criterion/evidence reconciliation diagnostics; never a case/admission verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]

def safe_path(base,relative):
    if not isinstance(relative,str) or not relative or Path(relative).is_absolute() or any(p in ('','.','..') for p in relative.split('/')):
        raise ValueError('Unsafe reconciliation evidence path')
    result=(base/relative).resolve()
    if not result.is_relative_to(base.resolve()):raise ValueError('Reconciliation evidence path escaped root')
    return result

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def report(root=ROOT,*,verify_local=False,repository_root=None):
    root=Path(root)
    read=lambda name:json.loads(safe_path(root,name).read_text())
    audit=read('acceptance/evidence-reconciliation.json')
    if (audit.get('kind')!='CRITERION_EVIDENCE_RECONCILIATION_NOT_ADMISSION'
            or audit.get('authenticAdmissionVerified') is not False or audit.get('caseBaselineUpdated') is not False
            or audit.get('operatingControl')!='DENY'):
        raise ValueError('Reconciliation cannot grant admission or change the case baseline')
    required_pins={'acceptance/cases.json','acceptance/issues.json','acceptance/execution-history.json',
        'acceptance/coverage-requirements.json','standards-inventory.json'}
    if set(audit['sourcePins'])!=required_pins:raise ValueError('Required reconciliation source pin missing')
    for name,sha in audit['sourcePins'].items():
        if digest(safe_path(root,name))!=sha:raise ValueError('Reconciliation source changed: '+name)
    expected_cases={f'AC{i:02}' for i in range(1,44)};expected_issues={f'EI{i:02}' for i in range(1,25)}
    original_cases=read('acceptance/cases.json')['cases'];original_issues=read('acceptance/issues.json')['issues']
    if len(original_cases)!=43 or len(original_issues)!=24:raise ValueError('Baseline case/issue count changed')
    cases={r['id']:r for r in original_cases}
    issues={r['id']:r for r in original_issues}
    if set(cases)!=expected_cases or set(issues)!=expected_issues:raise ValueError('Baseline case/issue coverage changed')
    rows=audit['cases'];work=audit['workstreams']
    if len(rows)!=43 or {r['caseId'] for r in rows}!=expected_cases:raise ValueError('Reconciliation must cover all 43 cases exactly once')
    if len(work)!=24 or {r['issueId'] for r in work}!=expected_issues:raise ValueError('Reconciliation must cover EI01-EI24 exactly once')
    if digest(safe_path(root,audit['issueObservation']))!=audit['issueObservationSHA256']:
        raise ValueError('Dated forge observation digest differs')
    observed=read(audit['issueObservation'])
    live=observed['issues']
    if (observed['kind']!='DATED_GITHUB_ISSUE_OBSERVATION_NOT_ADMISSION' or len(live)!=24
            or {r['issueId'] for r in live}!=expected_issues):raise ValueError('Complete dated forge observation required')
    for row in live:
        original=issues[row['issueId']]
        if (row['number']!=original['issueNumber'] or row['url']!=original['issueURL'] or row['state'] not in ('open','closed')
                or not re.fullmatch('[0-9a-f]{64}',row['bodySHA256'])):
            raise ValueError('Forge observation identity/state differs')
    evidence=audit['evidence'];evidence_ids={r['id'] for r in evidence};local_status=[]
    if len(evidence_ids)!=len(evidence):raise ValueError('Duplicate supporting evidence identity')
    for row in evidence:
        if (row['evidenceClass'] not in ('SUPPORTING_NOT_COMPLETE_ACCEPTANCE','LOCAL_RETAINED_SUPPORTING_NATIVE_EXECUTION')
                or row['authenticAdmissionVerified'] is not False or not row['scope']
                or not re.fullmatch('[0-9a-f]{64}',row['sha256'])):
            raise ValueError('Supporting evidence cannot assert admission')
        if row['availability']=='TRACKED_SOURCE_RECORD':
            if digest(safe_path(root,row['path']))!=row['sha256']:raise ValueError('Supporting source record digest differs: '+row['id'])
        elif row['availability']=='LOCAL_RETAINED_NOT_IMMUTABLY_PUBLISHED':
            if not row['path'].startswith('reports/'):raise ValueError('Local evidence must remain in reports')
            base=Path(repository_root) if repository_root is not None else root.parents[2]
            path=safe_path(base,row['path'])
            state='NOT_CHECKED'
            if verify_local:
                if not path.is_file() or digest(path)!=row['sha256']:raise ValueError('Local supporting evidence missing or changed: '+row['id'])
                native=json.loads(path.read_text())
                if native.get('result')!='PASS' or native.get('machinesCommit')!=row['testedSourceCommit']:
                    raise ValueError('Native supporting receipt source/result differs')
                matrix=native['recoveryProtectionFaults']
                if matrix['result']!='PASS' or matrix['coverage']['combinations']!=20 or matrix['domainAdmission'] is not False:
                    raise ValueError('Native matrix supporting scope differs')
                state='HASH_AND_DECLARED_SCOPE_CHECKED_NOT_ADMISSION'
            local_status.append({'id':row['id'],'status':state})
        else:raise ValueError('Unknown evidence availability')
    from report_completion import execution_history
    history=execution_history(root,expected_cases)
    passed=set(history['latest']['pendingReviewCaseIds']);blocked=set(history['latest']['blockedCaseIds'])
    for row in rows:
        cid=row['caseId'];original=cases[cid]
        if (row['primaryIssueId']!=original['primaryIssueId'] or row['admissionStatus']!='UNVERIFIED' or row['candidateStatusSource']!='acceptance/execution-history.json'
                or not row['remainingCriteria'] or not set(row['supportingEvidenceIds'])<=evidence_ids):
            raise ValueError('Case reconciliation changed ownership, scope or admission')
        expected='INDEXED_HISTORICAL_PASS_PENDING_REVIEW' if cid in passed else 'PARTIAL_SUPPORT_NO_COMPLETE_CASE'
        if row['assessment']!=expected:raise ValueError('Supporting probes cannot promote an indexed candidate case')
        if row['zeroAdapterEntryRequired'] is not (9<=int(cid[2:])<=25):raise ValueError('Pre-entry command-denial requirement changed')
    for row in work:
        original=issues[row['issueId']]
        if row['issueNumber']!=original['issueNumber'] or not row['closureGap'] or not set(row['supportingEvidenceIds'])<=evidence_ids:
            raise ValueError('Workstream identity/evidence gap changed')
        criteria=row['criteria']
        state=next(observation['state'] for observation in live if observation['issueId']==row['issueId'])
        assessment='ISSUE_CLOSED_NOT_REAUDITED' if state=='closed' else 'UNVERIFIED_FOR_COMPLETE_CLOSURE'
        if ([c['ordinal'] for c in criteria]!=list(range(1,len(original['acceptanceCriteria'])+1))
                or [c['requirement'] for c in criteria]!=original['acceptanceCriteria']
                or any(c['closureAssessment']!=assessment for c in criteria)):
            raise ValueError('Workstream criteria dropped or closure fabricated')
    step=audit['immediateExecutableNextStep']
    if (audit['formalDependencyRoot']['issueId']!='EI04' or step['caseId']!='AC01'
            or step['issueIds']!=['EI06','EI16','EI20'] or len(step['tasks'])!=4):
        raise ValueError('Reviewed formal dependency and immediate next step changed')
    return {'verificationType':'CRITERION_EVIDENCE_RECONCILIATION_NOT_ADMISSION','integrity':'PASS_NOT_AUTHENTICATED_ADMISSION',
        'caseCount':43,'workstreamCount':24,'issueObservationClientDate':observed['clientDate'],
        'observedClosedIssueIds':sorted(r['issueId'] for r in live if r['state']=='closed'),
        'observedOpenIssueIds':sorted(r['issueId'] for r in live if r['state']=='open'),
        'indexedCandidatePassPendingReviewCaseIds':sorted(passed),'indexedCandidateBlockedCaseIds':sorted(blocked),
        'historicalFailedCaseIds':history['historicalFailedCaseIds'],'candidateCounts':history['latest']['counts'],
        'additionalCompleteCasePassesFromSupportingProbes':0,'independentlyAdmittedCaseCount':0,
        'formalDependencyRoot':audit['formalDependencyRoot'],'immediateExecutableNextStep':step,
        'localEvidence':local_status,'sourceCurrency':'HISTORICAL_EVIDENCE_REQUIRES_FINAL_CANDIDATE_REQUALIFICATION',
        'authenticAdmissionVerified':False,'caseBaselineUpdated':False,'operatingControl':'DENY'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--verify-local-evidence',action='store_true');parser.add_argument('--repository-root',type=Path)
    args=parser.parse_args()
    try:print(json.dumps(report(args.root,verify_local=args.verify_local_evidence,repository_root=args.repository_root),indent=2))
    except (OSError,ValueError,KeyError,TypeError) as error:
        print(json.dumps({'integrity':'FAIL','error':str(error),'authenticAdmissionVerified':False}));return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
