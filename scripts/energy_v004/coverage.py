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


def audit(role_bindings=None):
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
    role_map = role_bindings if role_bindings is not None else json.loads((INPUTS.parent / 'role-bindings.json').read_text())['roles']
    expected_roles = {r['referenceRoleId']: r['templateId'] for r in catalog['genericRoleTemplates']}
    if len({r['roleId'] for r in role_map}) != len(role_map) or {r['roleId'] for r in role_map} != set(expected_roles):
        raise ValueError('Missing/duplicate/unknown functional role disposition')
    plant = {a['id']: a for a in manifest['plant']['assets']}
    required_kinds = {'pcc-switch':'breaker','transformer':'transformer','solar-array':'pv','solar-inverter':'inverter',
                      'battery-pack':'storage','battery-inverter':'inverter','protection-controller':'protection','meter':'meter',
                      'clock':'clock','critical-load':'critical_load','flexible-load':'flexible_load','evse':'evse','ev':'ev',
                      'microgrid-controller':'controller'}
    for role in role_map:
        status='NOMINAL_MODEL_PRESENT_ROLE_ACCEPTANCE_OPEN' if role['assetIds'] else 'UNBOUND_SIMULATOR_OR_PEER_REQUIRED'
        if role['disposition'] != status:
            raise ValueError('Unsupported functional coverage claim')
        if role['genericTemplateId'] != expected_roles[role['roleId']] or role['normativeEquivalenceClaimed'] is not False:
            raise ValueError('Wrong generic role template or unsupported equivalence')
        if any(ident not in plant for ident in role['assetIds']):
            raise ValueError('Unknown role simulator')
        if any(plant[a]['kind'] != required_kinds.get(role['roleId']) for a in role['assetIds']):
            raise ValueError('Wrong simulator kind for project role')
        if not role['limitation']:
            raise ValueError('Role limitations required')
    bound = {r['roleId']: r['assetIds'] for r in role_map}
    if bound['battery-inverter'] and any(plant[a].get('inverterId') not in bound['battery-inverter'] for a in bound['battery-pack']):
        raise ValueError('Battery inverter must not alias the PV-only inverter')
    if any(plant[a].get('inverterId') not in bound['solar-inverter'] for a in bound['solar-array']):
        raise ValueError('Solar role topology mismatch')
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
    return {'kind': 'V004_EI04_GAP_AUDIT_NOT_ACCEPTANCE',
            'roleBindingScope': 'PINNED_BACNET_ALL_ASSETS_INVENTORY_ONLY',
            'otherDomainProvidersAssessed': False, 'standards': rows,
            'missingCoverageRows': [r['standardId'] for r in rows if r['disposition'] == 'MISSING_COVERAGE_ROW'],
            'orphanCoverageRows': sorted(set(coverage) - {s['id'] for s in standards}),
            'nominalAssets': assets, 'sourcePointCount': len(points),
            'functionalRoles': role_map,
            'unboundFunctionalRoles': [r['roleId'] for r in role_map if not r['assetIds']],
            'additionalNominalAssetsWithoutPlanningRole': sorted(set(plant) - {a for r in role_map for a in r['assetIds']}),
            'normativeCoverageComplete': False, 'EI04Closed': False, 'domainAdmission': False}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
