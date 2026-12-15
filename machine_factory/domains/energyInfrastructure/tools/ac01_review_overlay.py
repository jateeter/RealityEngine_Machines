"""Read-only current review view; integrity is never approval or permission."""
import hashlib
import json
from pathlib import Path
from durable_storage import ROOT
from review_ac01_conditions import check_packet, validate_submission

PLAN = 'acceptance/ac01-r06-c05-readiness-plan.json'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def blob(root, name):
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > 4194304:
        raise ValueError('Bounded package evidence required: ' + name)
    return path.read_bytes()


def read(root, name):
    raw = blob(root, name)
    return json.loads(raw), sha(raw)


def build_overlay(root=ROOT):
    root = Path(root).resolve(strict=True)
    plan, plan_sha = read(root, PLAN)
    if plan['kind'] != 'R06_C05_CURRENT_READINESS_AND_ORDERED_WORKPLAN_NOT_APPROVAL':
        raise ValueError('Explicit current readiness inventory required')
    for name, pin in plan['sourcePins'].items():
        if sha(blob(root, name)) != pin:
            raise ValueError('Readiness evidence changed: ' + name)
    register = check_packet(root)
    decisions, decision_sha = read(root, 'acceptance/ac01-condition-decisions.json')
    _, register_sha = read(root, 'acceptance/ac01-condition-register.json')
    validate_submission(register, decisions, register_sha)
    if decisions['reviewerAppointmentSHA256'] != register['reviewerAppointmentSHA256']:
        raise ValueError('Reviewer appointment differs')
    for flag in ('parentReviewDecisionsChanged', 'independentEngineeringReviewSatisfied',
                 'signedCertificateIssued', 'cryptographicSignatureVerified',
                 'completeCaseExecuted', 'caseBaselineUpdated', 'domainAdmission'):
        if decisions.get(flag) is not False:
            raise ValueError('Original condition receipt promoted authority')
    rows = {r['id']: {'id': r['id'], 'category': r['category'], 'status': 'OPEN',
                     'evidence': []} for r in register['conditions']}
    for decision in decisions['decisions']:
        if decision.get('evidenceRef') and read(root, decision['evidenceRef'])[1] != decision['evidenceSHA256']:
            raise ValueError('Recorded condition evidence changed')
        row = rows[decision['conditionId']]
        row['status'] = decision['conditionStatus']
        row['evidence'].append({'path': 'acceptance/ac01-condition-decisions.json', 'sha256': decision_sha})
    for cid, name in [('R01-C02', 'ac01-r01-c02-owner-disposition.json'),
                      ('R06-C04', 'ac01-r06-c04-owner-disposition.json')]:
        relative = 'acceptance/' + name
        value, pin = read(root, relative)
        if (value['conditionId'] != cid or value['reviewerIdentity'] != decisions['reviewerIdentity']
                or value['reviewClass'] != 'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT'
                or value['reviewerAppointmentSHA256'] != register['reviewerAppointmentSHA256']
                or value['priorConditionDecisionRecordSHA256'] != decision_sha
                or read(root.parents[2], value['evidencePath'])[1] != value['evidenceSHA256']):
            raise ValueError('Additive owner decision/evidence join differs: ' + cid)
        for flag in ('independentReviewCompleted', 'signedCertificateIssued', 'domainAdmission', 'AC01Accepted'):
            if value.get(flag) is not False:
                raise ValueError('Scoped owner decision promoted acceptance')
        if cid == 'R06-C04':
            if (value['conditionSatisfiedForAcceptedScope'] is not True
                    or value['acceptedScope'] != 'PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION'
                    or value['R06C05Satisfied'] is not False
                    or value['explicitUserResponse'] != 'Accept R06-C04 for the pinned nominal scope'):
                raise ValueError('Exact accepted C04 scope required')
            rows[cid]['status'] = 'SATISFIED_EXACT_PINNED_NOMINAL_SCOPE'
        else:
            if value['nominalScopeAccepted'] is not True or value['completeConditionClosureIssued'] is not False:
                raise ValueError('R01 boundary restriction is not broader closure')
            rows[cid]['status'] = 'NOMINAL_RESTRICTION_ACCEPTED_NOT_BROADER_CLOSURE'
        rows[cid]['evidence'].append({'path': relative, 'sha256': pin})
    review, review_sha = read(root, 'acceptance/ac01-engineering-review.json')
    parents = {r['id']: r['disposition'] for r in review['decisions']}
    if len(parents) != 8 or parents['R01'] != 'ACCEPT_FOR_DECLARED_SCOPE':
        raise ValueError('Exact parent review inventory required')
    if any(parents['R%02d' % n] != 'PENDING' for n in range(2, 9)):
        raise ValueError('Use a separately authenticated new parent decision; do not rewrite history')
    scenario, scenario_sha = read(root, 'assets/ac01-dispatch-scenario.json')
    cases, _ = read(root, 'acceptance/cases.json')
    case = next(c for c in cases['cases'] if c['id'] == 'AC01')
    if case['status'] != 'NOT_RUN' or case['resultReceipt'] is not None:
        raise ValueError('Unreviewed case baseline promotion')
    result = {'kind': 'AC01_CURRENT_REVIEW_OVERLAY_NOT_EXECUTION_PERMISSION',
              'planSHA256': plan_sha, 'reviewSHA256': review_sha,
              'scenarioSHA256': scenario_sha, 'reviewClass': decisions['reviewClass'],
              'conditions': list(rows.values()), 'parentReviews': parents,
              'pendingParentReviews': [k for k, v in parents.items() if v == 'PENDING'],
              'criteria': plan['criteria'], 'caseStatus': case['status'],
              'completeCaseExecuted': False, 'caseBaselineUpdated': False,
              'independentReviewCompleted': False, 'signedCertificateIssued': False,
              'executionAuthorized': False, 'domainAdmission': False}
    if len(result['criteria']) != 10 or [x['id'] for x in result['criteria']] != [x['id'] for x in scenario['criteria']]:
        raise ValueError('Exact ten-criterion applicability matrix required')
    result['overlaySHA256'] = sha(canonical(result))
    return result


if __name__ == '__main__':
    print(json.dumps(build_overlay(), indent=2))
