#!/usr/bin/env python3
"""Render a dated EI/AC planning join without granting acceptance or changing evidence.

No live requests. Forge states and CI object digests come from explicit captured
inputs. --ci-repo independently rechecks external Git objects when available.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FACTORY = ROOT/'machine_factory/domains/energyInfrastructure'
HANDOFF = ROOT/'docs/handoffs/energy-infrastructure'
INPUT = HANDOFF/'closure-matrix'
JSON_OUT = HANDOFF/'evidence-closure-matrix.json'
MD_OUT = HANDOFF/'EVIDENCE_CLOSURE_MATRIX.md'


def load(path):
    return json.loads(path.read_text())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inside(relative):
    path = (ROOT/relative).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError('Repository-relative evidence path required')
    return path


def build(ci_repo=None):
    snapshot = load(INPUT/'forge-snapshot.json')
    annotations = load(INPUT/'review-annotations.json')
    spec = load(FACTORY/'acceptance/issues.json')
    cases = load(FACTORY/'acceptance/cases.json')['cases']
    old = load(FACTORY/'acceptance/evidence-reconciliation.json')
    overlay = load(HANDOFF/'current-status.json')
    old_cases = {x['caseId']: x for x in old['cases']}
    old_ei = {x['issueId']: x for x in old['workstreams']}
    coverage = {x['id']: x for x in overlay['cases']}
    nominal_run = load(HANDOFF/'ac01-reviewed-nominal-run-evidence.json')
    nominal_owner = load(HANDOFF/'ac01-nominal-owner-acceptance-receipt.json')
    observed = {x['number']: x for x in snapshot['issues']['machines'].values()}
    assert snapshot['issues']['ci']['i1087']['state'] == 'CLOSED', 'V0.0.3 closeout changed: explicit review required'
    evidence = []
    def local(ident, relative, kind, scope, recorded=None):
        path = inside(relative)
        present = path.is_file()
        actual = sha(path.read_bytes()) if present else None
        availability = ('TRACKED_BYTES_MATCH' if recorded in (None, actual) else 'RECORDED_DIGEST_DIFFERS') if present else 'UNAVAILABLE_AT_INDEXED_PATH'
        evidence.append({'id': ident, 'repository': 'jateeter/RealityEngine_Machines',
            'path': relative, 'sourceCommit': snapshot['machinesSourceCommit'],
            'sha256': actual, 'recordedHistoricalSHA256': recorded,
            'availability': availability, 'evidenceClass': kind, 'scope': scope,
            'url': ('https://github.com/jateeter/RealityEngine_Machines/blob/'+snapshot['machinesSourceCommit']+'/'+relative) if present else None,
            'grantsGeneralCaseAcceptance': False})
    for item in old['evidence']:
        local(item['id'], (FACTORY/ item['path']).relative_to(ROOT).as_posix(),
            item['evidenceClass'], item['scope'], item['sha256'])
    for item in annotations['localEvidence']:
        local(item['id'], item['path'], item['evidenceClass'], item['scope'])
    for item in annotations['externalEvidence']:
        if ci_repo is not None:
            raw = subprocess.check_output(['git', '-C', str(ci_repo), 'show', item['commit']+':'+item['path']])
            assert sha(raw) == item['sha256'], item['id']+' pinned CI bytes differ'
        evidence.append({'id': item['id'], 'repository': item['repo'], 'path': item['path'],
            'sourceCommit': item['commit'], 'sha256': item['sha256'],
            'availability': 'CAPTURED_PINNED_CI_GIT_OBJECT', 'evidenceClass': item['evidenceClass'],
            'scope': item['scope'], 'url': 'https://github.com/'+item['repo']+'/blob/'+item['commit']+'/'+item['path'],
            'grantsGeneralCaseAcceptance': False})
    history = load(FACTORY/'acceptance/execution-history.json')
    runs = {x['id']: [] for x in cases}
    for entry in history['entries']:
        path = FACTORY/entry['path']
        assert sha(path.read_bytes()) == entry['sha256'], 'Historical execution index changed'
        packet = load(path)
        ident = 'RUN_'+entry['id'].upper().replace('-', '_')
        local(ident, path.relative_to(ROOT).as_posix(), 'HISTORICAL_CASE_EXECUTION_NOT_ACCEPTANCE',
            'Recorded case status on its own source; not final-candidate execution or independent acceptance.', entry['sha256'])
        for case in packet['cases']:
            assert case['caseId'] in runs
            runs[case['caseId']].append({'evidenceId': ident, 'sourceCommit': packet['sourceCommit'],
                'completedAt': packet['completedAt'], 'executionStatus': case['executionStatus'], 'detail': case['detail']})
    catalog = {x['id']: x for x in evidence}
    assert len(catalog) == len(evidence), 'Duplicate evidence ID'
    case_rows = []
    for case in cases:
        cid = case['id']
        refs = list(dict.fromkeys(old_cases[cid]['supportingEvidenceIds']+annotations['caseEvidenceAdds'].get(cid, [])
            +[r['evidenceId'] for r in runs[cid] if r['executionStatus'] != 'BLOCKED_NOT_EXECUTED']))
        current = annotations['caseGapUpdates'].get(cid, old_cases[cid]['remainingCriteria'])
        pending_pass = any(r['executionStatus']=='EXECUTED_PASS_PENDING_REVIEW' for r in runs[cid])
        case_rows.append({'id': cid, 'title': case['title'], 'primaryWorkstream': case['primaryIssueId'],
            'accountableRole': case['ownerRole'], 'frozenGeneralStatus': case['status'],
            'recordedScopedDisposition': coverage[cid]['currentScopedDisposition'],
            'generalClosure': 'OPEN_NO_GENERAL_ACCEPTANCE_GRANTED', 'workMilestone': 'release-v0.0.4',
            'reviewDisposition': ('AUTHOR_OWNER_NOMINAL_ONLY_GENERAL_REVIEW_OPEN' if cid=='AC01' else
                'HISTORICAL_CANDIDATE_PASS_REVIEW_AND_FINAL_SOURCE_REQUIRED' if pending_pass else
                'COMPLETE_CASE_ACCEPTANCE_NOT_RECORDED_IN_SELECTED_EVIDENCE'),
            'blockerCategories': ['GENERAL_SCOPE_INTEGRATION','FINAL_CANDIDATE_EXECUTION','INDEPENDENT_REVIEW'] if cid=='AC01' else
                ['FINAL_CANDIDATE_EXECUTION','AUTHORITY_RIGHTS_REVIEW','INDEPENDENT_REVIEW'] if pending_pass else
                ['COMPLETE_CASE_INTEGRATION','INDEPENDENT_ORACLE','INDEPENDENT_REVIEW'],
            'laterScopedExecution': {'evidenceId':'NOMINAL_RUN','executionInputCommit':nominal_run['executionInputCommit'],
                'acceptanceEvidenceId':'NOMINAL_OWNER','executedSourceCommit':nominal_owner['executedSourceCommit'],
                'decision':nominal_owner['decision'],'scope':'NOMINAL_WORKFLOW_PROOF_ONLY'} if cid=='AC01' else None,
            'caseSpecificExecutionHistory': runs[cid], 'evidenceIds': refs,
            'unavailableEvidenceIds': [i for i in refs if catalog[i]['availability'] in ('UNAVAILABLE_AT_INDEXED_PATH','RECORDED_DIGEST_DIFFERS')],
            'historicalAssessment': {'source': 'acceptance/evidence-reconciliation.json', **old_cases[cid]},
            'currentRemainingScope': current, 'nextAction': current,
            'requiredPassCriteria': case['passCriteria'], 'requiredEvidence': case['requiredEvidence'],
            'preconditions': case['preconditions'], 'standardIds': case['standardIds'], 'riskIds': case['riskIds'],
            'closureDecisionRequired': 'Accountable exact-candidate case disposition with independent evidence; nominal owner proof is separate',
            'namedRoleAssignmentVerified': False})
    by_case = {x['id']: x for x in case_rows}
    ei_rows = []
    for issue in spec['issues']:
        ident = issue['id'];forge = observed[issue['issueNumber']]
        refs = list(dict.fromkeys(old_ei[ident]['supportingEvidenceIds']+annotations['workstreamEvidenceAdds'][ident]))
        closed = forge['state'] == 'CLOSED'
        ei_rows.append({'id': ident, 'title': issue['title'], 'issue': forge,
            'closureState': 'CLOSED_RECORDED_NOT_REAUDITED' if closed else 'OPEN_NOT_CLOSED_BY_SUPPORTING_EVIDENCE',
            'workMilestone': 'release-v0.0.3' if closed else 'release-v0.0.4',
            'accountableRoles': issue['accountableRoles'], 'responsibleRepositories': issue['responsibleRepositories'],
            'namedRoleAssignmentsVerified': False, 'dependsOn': issue['dependsOn'],
            'blockerCategories': annotations['workstreamBlockerCategories'][ident],
            'openDependencyIds': [d for d in issue['dependsOn'] if observed[next(x['issueNumber'] for x in spec['issues'] if x['id']==d)]['state']=='OPEN'],
            'primaryCaseIds': issue['primaryCaseIds'], 'relatedCaseIds': issue['caseIds'],
            'evidenceIds': refs, 'unavailableEvidenceIds': [i for i in refs if catalog[i]['availability'] in ('UNAVAILABLE_AT_INDEXED_PATH','RECORDED_DIGEST_DIFFERS')],
            'implementationAssessment': 'Recorded published closure; downstream qualification is separate' if closed else 'Supporting artifacts/components are indexed; completeness and closure are not inferred from file presence',
            'executionSummary': [{'caseId': c, 'hasHistoricalCandidatePass': any(r['executionStatus']=='EXECUTED_PASS_PENDING_REVIEW' for r in by_case[c]['caseSpecificExecutionHistory']),
                'scopedAcceptance': by_case[c]['recordedScopedDisposition']} for c in issue['primaryCaseIds']],
            'historicalAssessment': old_ei[ident], 'nextAction': annotations['workstreamNextActions'][ident],
            'originalAcceptanceCriteria': issue['acceptanceCriteria'], 'requiredArtifacts': issue['requiredArtifacts'],
            'implementationChecklist': issue['implementationChecklist'],
            'closureDecisionRequired': 'Preserve recorded closure' if closed else 'Named accountable review of original criteria and exact candidate; close issue only after evidence supports its scope'})
    preserve = ['acceptance/cases.json','acceptance/issues.json','acceptance/workplan.json',
        'acceptance/completion-workplan.json','acceptance/evidence-reconciliation.json','acceptance/execution-history.json',
        *[x['path'] for x in history['entries']]]
    preserved = {(FACTORY/p).relative_to(ROOT).as_posix(): sha((FACTORY/p).read_bytes()) for p in preserve}
    for name in ['current-status.json','ac01-reviewed-nominal-run-evidence.json',
                 'ac01-nominal-owner-acceptance-receipt.json','ac01-nominal-workflow-proof-baseline.json','ac01-test-only-admission-evidence.json']:
        p = HANDOFF/name;preserved[p.relative_to(ROOT).as_posix()] = sha(p.read_bytes())
    result = {'schemaVersion': '1.0.0', 'kind': 'EI_AC_EVIDENCE_TO_CLOSURE_MATRIX_NOT_ACCEPTANCE',
        'asOf': snapshot['capturedAt'], 'sourceCommits': {'machines': snapshot['machinesSourceCommit'], 'ci': snapshot['ciSourceCommit']},
        'policy': annotations['policy'], 'v003CloseoutState': snapshot['issues']['ci']['i1087']['state'],
        'newBehavioralExecutionPerformed': False, 'generalAcceptanceGranted': False, 'admissionGranted': False,
        'roleAssignmentScope': 'Roles are from original issue/case contracts; no named appointment or independence is inferred',
        'historicalScope': 'Selected explicit execution index plus dated component records; not an exhaustive claim about all runs ever performed',
        'summary': {'workstreams': len(ei_rows), 'recordedClosedWorkstreams': sum(x['issue']['state']=='CLOSED' for x in ei_rows),
            'openWorkstreams': sum(x['issue']['state']=='OPEN' for x in ei_rows), 'cases': len(case_rows),
            'nominalWorkflowProofAcceptedCases': [x['id'] for x in case_rows if x['recordedScopedDisposition']=='ACCEPTED_NOMINAL_WORKFLOW_PROOF_ONLY'],
            'historicalCandidatePassPendingReviewCases': [x['id'] for x in case_rows if any(r['executionStatus']=='EXECUTED_PASS_PENDING_REVIEW' for r in x['caseSpecificExecutionHistory'])],
            'historicalFailedCasesRetained': [x['id'] for x in case_rows if any(r['executionStatus']=='EXECUTED_FAIL' for r in x['caseSpecificExecutionHistory'])],
            'generalCaseClosuresGranted': 0, 'unavailableEvidenceIds': [x['id'] for x in evidence if x['availability']=='UNAVAILABLE_AT_INDEXED_PATH'],
            'digestMismatchEvidenceIds': [x['id'] for x in evidence if x['availability']=='RECORDED_DIGEST_DIFFERS']},
        'historicalSourcesSHA256': preserved, 'inputSHA256': {p.name: sha(p.read_bytes()) for p in [INPUT/'forge-snapshot.json',INPUT/'review-annotations.json']},
        'evidence': evidence, 'workstreams': ei_rows, 'cases': case_rows}
    validate(result)
    return result


def validate(matrix):
    assert [x['id'] for x in matrix['workstreams']] == [f'EI{i:02}' for i in range(1,25)]
    assert [x['id'] for x in matrix['cases']] == [f'AC{i:02}' for i in range(1,44)]
    assert matrix['v003CloseoutState']=='CLOSED' and matrix['policy']['newWorkMilestone']=='release-v0.0.4'
    assert not matrix['generalAcceptanceGranted'] and not matrix['admissionGranted']
    assert matrix['summary']['generalCaseClosuresGranted']==0
    assert matrix['summary']['nominalWorkflowProofAcceptedCases']==['AC01']
    assert 'AC33' in matrix['summary']['historicalFailedCasesRetained']
    evidence = {x['id']: x for x in matrix['evidence']}
    for row in matrix['workstreams']+matrix['cases']:
        assert row['nextAction'] and all(i in evidence for i in row['evidenceIds'])
        assert all(i in evidence and evidence[i]['availability'] in ('UNAVAILABLE_AT_INDEXED_PATH','RECORDED_DIGEST_DIFFERS') for i in row['unavailableEvidenceIds'])
    for row in matrix['cases']:
        assert row['generalClosure']=='OPEN_NO_GENERAL_ACCEPTANCE_GRANTED'
        assert row['frozenGeneralStatus']=='NOT_RUN' and row['workMilestone']=='release-v0.0.4'
        assert row['requiredPassCriteria'] and row['requiredEvidence']
    for n,row in enumerate(matrix['workstreams'],1):
        assert row['issue']['state']==('CLOSED' if n<=3 else 'OPEN')
        assert row['workMilestone']==('release-v0.0.3' if n<=3 else 'release-v0.0.4')


def markdown(matrix):
    catalog = {x['id']: x for x in matrix['evidence']}
    def text(value):return str(value).replace('|','\\|').replace('\n',' ')
    def refs(ids):
        return ', '.join('['+i+']('+catalog[i]['url']+')' if catalog[i]['url'] else i+' **UNAVAILABLE**' for i in ids) or 'No specific execution packet indexed; inspect original criteria'
    out = ['# EI01–EI24 / AC01–AC43 evidence-to-closure matrix', '',
        'Dated '+matrix['asOf']+'. Generated by `scripts/build-energy-closure-matrix.py`; review annotations and the forge snapshot are explicit inputs. [Complete machine-readable rows](evidence-closure-matrix.json).', '',
        '**This is a planning/evidence join, not acceptance or authority.** EI01–EI03 remain recorded CLOSED; EI04–EI24 stay OPEN in V0.0.4. V0.0.3 closeout remains CLOSED, including its separately recorded owner amendment. No historical case or receipt is changed.', '',
        'AC01 has author/owner acceptance solely for the nominal workflow proof. AC26/AC27/AC28/AC29/AC33 have selected historical candidate passes pending review. AC33 also retains its earlier failure. None is promoted to general acceptance by this matrix. Component references are supporting context, not assertions that a full case executed.', '',
        'Responsible roles come from the original contracts; named appointments, reviewer competence and independence are not inferred. The JSON retains full criteria, preconditions, artifact requirements, historical assessments and each selected case-run result, including blocked outcomes.', '',
        '## Evidence availability finding', '',
        'The historical NATIVE_MATRIX reference points to an unavailable indexed report, `reports/ei-protection-matrix-399fe067/work/joint-plant-report.json` beneath the factory. Its recorded digest is retained, but the bytes were not found there or in the searched portable index. This is not a claim that no copy exists elsewhere. Recover and publish the exact original bytes from an authorized retained source, or keep this record unavailable and use a clearly separate fresh qualification. A recorded hash alone does not make evidence portable.', '',
        '## EI workstreams', '', '| ID / recorded issue | Accountable roles | Supporting evidence | Next action for closure |', '|---|---|---|---|']
    for row in matrix['workstreams']:
        out.append('| ['+row['id']+']('+row['issue']['url']+') '+text(row['title'].split(']')[-1].strip())+' — '+row['issue']['state']+' / '+row['workMilestone']+' | '+text('; '.join(row['accountableRoles']))+' | '+refs(row['evidenceIds'])+' | '+text(row['nextAction'])+' |')
    out += ['', '## Acceptance cases', '', 'Every general case remains open. “Historical candidate pass” is a recorded execution status on another source/scope, not independent acceptance or final-candidate qualification. “Component support only” means no executed pass in this selected case index, not that no test has ever run.', '', '| Case / owner | Recorded execution or scope | Supporting evidence | Remaining case-specific closure work |', '|---|---|---|---|']
    for row in matrix['cases']:
        statuses = [r['executionStatus'] for r in row['caseSpecificExecutionHistory']]
        label = 'Nominal workflow proof ACCEPTED; general scope OPEN' if row['id']=='AC01' else ('Historical candidate PASS pending review' if 'EXECUTED_PASS_PENDING_REVIEW' in statuses else 'Component support only in selected index')
        if 'EXECUTED_FAIL' in statuses:label += '; earlier FAIL retained'
        out.append('| '+row['id']+' '+text(row['title'])+' / '+text(row['accountableRole'])+' | '+label+' | '+refs(row['evidenceIds'])+' | '+text(row['currentRemainingScope'])+' |')
    out += ['', '## Evidence catalog and limits', '', '| Evidence | Class / availability | Recorded scope and limitation |', '|---|---|---|']
    for item in matrix['evidence']:
        out.append('| '+refs([item['id']])+' | '+item['evidenceClass']+' / '+item['availability']+' | '+text(item['scope'])+' |')
    out += ['', '## Reading and maintaining the join', '',
        '- The three indexed accounting runs keep their exact source commits, results and details in JSON. An old blocked outcome is not used to erase later nominal or component execution.',
        '- Original workstream criteria are retained literally, including historical standard counts; current applicability/class review, not that old count, determines complete coverage.',
        '- CI evidence links pin exact commits and byte digests. Broker publication, synthetic Source restart, profile qualification and audit recovery are not native PE/TTL/all-voter or operating acceptance.',
        '- Source-missing, mapping/identity drift, rights/authority, independent review and final-candidate integration must be resolved explicitly. No default PASS, signed reviewer decision, case promotion or admission receipt is generated.',
        '- Freeze a release candidate, rerun applicable cases with independent oracles, record actual reviewer dispositions, then update issues and the real admission ledger. Keep new work V0.0.4.', '',
        '## Reproduce', '', '```bash', 'python3 scripts/build-energy-closure-matrix.py --check', 'python3 scripts/build-energy-closure-matrix.py --check --ci-repo /path/to/RealityEngine_CI', 'python3 scripts/verify-energy-current-status.py', 'python3 scripts/verify-energy-handoff.py', '```', '',
        '`--check` is offline and checks reproducible rendering plus local source integrity. The optional CI checkout verifies each captured external Git object; without it, external metadata is not re-fetched. No current endpoint health, new behavioral execution, independent approval or global scan is implied.', '']
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--ci-repo', type=Path)
    args = parser.parse_args()
    result = build(args.ci_repo)
    rendered = {JSON_OUT: json.dumps(result,indent=2)+'\n', MD_OUT: markdown(result)}
    if args.check:
        for path,want in rendered.items():
            assert path.read_text()==want, path.name+' is stale'
    else:
        for path,value in rendered.items():path.write_text(value)
    print(json.dumps({'result':'PASS','mode':'CHECK' if args.check else 'GENERATE','summary':result['summary'],'acceptanceGranted':False}))


if __name__=='__main__':
    main()
