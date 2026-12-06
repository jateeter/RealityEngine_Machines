#!/usr/bin/env python3
"""Check initial review inventory integrity; this is not a wire qualification gate."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    root = Path(root)
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)
    def read(name):
        return json.loads((root / 'acceptance' / name).read_text())
    audit = read('oasis-archive-audit.json')
    inventory = read('oasis-wire-inventory.json')
    plan = read('oasis-engineering-review.json')
    baseline = read('oasis-review-baseline.json')
    findings = read('oasis-review-findings.json')
    base = 'docs.oasis-open.org/energyinterop/ei/v1.0/os/'
    expected = {(base + a['path'], op) for a in audit['artifacts'] for op in a['interfaceOperations']}
    actual = [(o['source'], o['name']) for o in inventory['operations']]
    require(len(actual) == len(set(actual)) and set(actual) == expected, 'WSDL operation inventory differs from authoritative audit')
    require(inventory['operationDeclarationCount'] == len(expected), 'Operation denominator drift')
    require(inventory['serviceDocumentCount'] == len({s for s, _ in expected}), 'Service denominator drift')
    require(inventory['archiveSHA256'] == audit['archiveSHA256'] == baseline['archiveSHA256'], 'Archive pin drift')
    artifacts = {a['path']: a['sha256'] for a in inventory['artifacts']}
    require(len(artifacts) == inventory['artifactCount'], 'Artifact inventory duplicates/count drift')
    require(all(artifacts.get(base + a['path']) == a['sha256'] for a in audit['artifacts']), 'Official artifact pin drift')
    for row in baseline['inputs']:
        path = root / row['path']
        safe = not Path(row['path']).is_absolute() and path.resolve().is_relative_to(root.resolve())
        require(safe, 'Unsafe baseline path')
        if not safe:
            continue
        if path.is_file():
            require(hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256'], 'Review input pin drift: ' + row['path'])
        elif not path.is_file():
            errors.append('Review input unavailable: ' + row['path'])
    steps = {s['id']: s for s in plan['steps']}
    require(len(plan['steps']) == 12 and set(steps) == {f'W{i:02d}' for i in range(1, 13)}, 'Missing/duplicate review workstep')
    require(all(isinstance(s['issue'], int) and s['issue'] > 0 for s in steps.values()), 'Workstep lacks issue tracking')
    for name, step in steps.items():
        require(all(d in steps and d != name for d in step['dependsOn']), 'Invalid workstep dependency')
    require(plan['approval'] == 'OWNER_ACCEPTANCE' and plan['ownerAcceptance'] == 'PENDING', 'Owner acceptance must remain pending')
    require(plan['conformanceTarget'] == 'EI_1_0_OS_2014_ALTERNATE_INTEROP_15_1_5_INTEGRATION', 'Owner-selected integration conformance target changed')
    require(plan['standardsCompliancePolicy'] == 'standards-compliance.json', 'Missing owner integration boundary')
    require(plan['milestone'] == 'release-v0.0.4', 'Milestone changed')
    for obj in [inventory, plan, baseline, findings]:
        require(obj['fullConformance'] is False and obj['domainAdmission'] is False, 'Initial review cannot grant conformance/admission')
    require(all(o['implementation'] == 'NOT_QUALIFIED' and not o['wireEvidence'] for o in inventory['operations']), 'Static operation inventory cannot grant qualification')
    require(all(x['qualification'] == 'NOT_RUN' for x in inventory['officialXMLArtifacts'] + inventory['bindings']), 'Static XML/binding inventory cannot grant qualification')
    require(all(f['status'] == 'OPEN' for f in findings['findings']), 'Initial findings require real resolution evidence')
    return errors


if __name__ == '__main__':
    errors = check()
    print(json.dumps({'kind': 'INITIAL_REVIEW_INTEGRITY_ONLY', 'result': 'FAIL' if errors else 'PASS',
                      'errors': errors, 'fullConformance': False, 'domainAdmission': False}, indent=2))
    raise SystemExit(bool(errors))
