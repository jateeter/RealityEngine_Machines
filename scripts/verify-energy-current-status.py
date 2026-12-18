#!/usr/bin/env python3
"""Check additive release/coverage claims without modifying sealed evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / 'docs/handoffs/energy-infrastructure'
FACTORY = ROOT / 'machine_factory/domains/energyInfrastructure'


def main():
    status = json.loads((HANDOFF / 'current-status.json').read_text())
    cases = json.loads((FACTORY / 'acceptance/cases.json').read_text())['cases']
    baseline = json.loads((HANDOFF / 'ac01-nominal-workflow-proof-baseline.json').read_text())
    assert len(cases) == len(status['cases']) == 43
    assert [(c['id'], c['title'], c['status']) for c in cases] == [
        (c['id'], c['title'], c['frozenGeneralStatus']) for c in status['cases']]
    assert sum(c['currentScopedDisposition'] == 'ACCEPTED_NOMINAL_WORKFLOW_PROOF_ONLY'
               for c in status['cases']) == 1
    assert status['cases'][0]['id'] == 'AC01'
    assert status['coverage']['generalAcceptancePassesAdded'] == 0
    assert len(baseline['cases']) == 43
    assert len(status['workstreams']) == 24
    assert [w['id'] for w in status['workstreams']] == [f'EI{i:02}' for i in range(1,25)]
    for i, row in enumerate(status['workstreams'], 1):
        assert row['state'] == ('CLOSED' if i <= 3 else 'OPEN')
        assert row['milestone'] == ('release-v0.0.3' if i <= 3 else 'release-v0.0.4')
    assert status['releaseBoundary']['fullDomainCompletionRequiredForV003'] is False
    for key in ['productionAdmission', 'independentCertification',
                'electricityCarbonIntensityComputed', 'physicalEquipmentQualified']:
        assert status['claims'][key] is False
    for name, receipt in status['evidence'].items():
        assert hashlib.sha256((HANDOFF / name).read_bytes()).hexdigest() == receipt['sha256']
    index = json.loads((HANDOFF / 'documentation-index.json').read_text())['documents']
    expected_docs = {p.relative_to(ROOT).as_posix() for base in (FACTORY, HANDOFF)
                     for p in base.rglob('*.md') if p != HANDOFF / 'CURRENT_STATUS.md'}
    assert {row['path'] for row in index} == expected_docs
    for row in index:
        assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256']
    manifest = json.loads((ROOT / 'domains/domain-manifest.json').read_text())
    assert 'energy-infrastructure' not in manifest['domains']
    assert not (ROOT / 'machines/domains/energy-infrastructure').exists()
    assert len(list((FACTORY / 'candidate-machines').glob('*.json'))) == 1
    print('PASS: 43-case / 24-workstream current overlay, pinned evidence and release boundaries; no approval granted')


if __name__ == '__main__':
    main()
