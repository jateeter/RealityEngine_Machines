"""Evidence-derived EI04 coverage; never promotes normative or runtime claims."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / 'docs/handoffs/energy-infrastructure-v004/inputs'
FACTORY = ROOT / 'machine_factory/domains/energyInfrastructure'


def inputs():
    receipt = json.loads((INPUTS / 'provenance.json').read_text())
    for name, sha in receipt['files'].items():
        if hashlib.sha256((INPUTS / name).read_bytes()).hexdigest() != sha:
            raise ValueError('Provider snapshot digest mismatch')
    return tuple(json.loads((INPUTS / name).read_text()) for name in
                 ('all-assets-manifest.json', 'asset-model-contract.json'))


def audit():
    manifest, contract = inputs()
    catalog = json.loads((FACTORY / 'assets/asset-class-catalog.json').read_text())
    standards = json.loads((FACTORY / 'standards-inventory.json').read_text())['standards']
    coverage = {r['standardId']: r for r in catalog['standardCoverage']}
    if len(coverage) != len(catalog['standardCoverage']) or len({r['id'] for r in standards}) != len(standards):
        raise ValueError('Duplicate standards/coverage identity')
    points = [dict(p, deviceInstance=d['deviceInstance'])
              for d in manifest['devices'] for p in d['points']]
    if len({p['sourceId'] for p in points}) != len(points):
        raise ValueError('Duplicate Source')
    assets = []
    for template in contract['templates']:
        observations = {(p['property'], p['unit']) for p in points if p['assetId'] == template['assetId']}
        expected = {(p['property'], p['unit']) for p in template['observations']}
        if observations != expected:
            raise ValueError('Template/Source observation mismatch: ' + template['assetId'])
        assets.append({'assetId': template['assetId'], 'kind': template['kind'],
                       'observationBindings': len(observations), 'nominalTemplateMapped': True,
                       'normativeClassQualified': False, 'mqttWireQualified': False})
    if {p['assetId'] for p in points} != {a['assetId'] for a in assets}:
        raise ValueError('Orphan Source or template')
    rows = []
    for standard in standards:
        prior = coverage.get(standard['id'])
        rows.append({'standardId': standard['id'], 'reference': standard['reference'],
                     'disposition': prior['disposition'] if prior else 'MISSING_COVERAGE_ROW',
                     'fulfillmentReceipt': prior.get('fulfillmentReceipt') if prior else None,
                     'classTemplateBindings': [
                         {'classId': t['classId'], 'templateId': t['templateId'], 'classKind': t['classKind']}
                         for t in catalog['templates'] if t['standardId'] == standard['id']],
                     'closure': 'OPEN_REVIEW_REQUIRED'})
    return {'kind': 'V004_EI04_GAP_AUDIT_NOT_ACCEPTANCE', 'standards': rows,
            'missingCoverageRows': [r['standardId'] for r in rows if r['disposition'] == 'MISSING_COVERAGE_ROW'],
            'orphanCoverageRows': sorted(set(coverage) - {s['id'] for s in standards}),
            'nominalAssets': assets, 'sourcePointCount': len(points),
            'normativeCoverageComplete': False, 'EI04Closed': False, 'domainAdmission': False}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
