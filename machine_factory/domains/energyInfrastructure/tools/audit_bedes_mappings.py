#!/usr/bin/env python3
"""Audit pinned public BEDES mapping inputs; never infer wire conformance from labels."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
WEBSITE_COMMIT = 'cf0180b170180da190e5844bab9ef1ab5e45eeed'
SCHEMA_COMMIT = 'b167d8b2867dfada909ed169ebd7ef71b43be1e8'
PINS = {
    'bedes_online_dictionary_uuid-terms.xml': '74159dea60af9e054ed587be3b197a0d3b882d5da4e0018238cbacaa1bb9af28',
    'bedes_online_dictionary_uuid-lo.xml': '5cfdddf2e40626e5e893aa9e5442f5786dd1d04d28ead915914b041a213701a9',
    'bedes-mappings-terms.csv': '45e42b3179d972bee1f16b83512eacc0a871a6158073e29affa34e355048ba59',
    'bedes-mappings-enumerations.csv': '84c581430f10386ec7b3ab2f317f3b77d28f09ccb7b30f54e8fc1bddb7257ca7',
    'BuildingSync.xsd': '703551d28a3c9c8d8867babc2db7d8799fd2441394f273cd43b856277e948392',
    'LICENSE.md': 'b613dbc1b4f91dd19a92930b80848b6a72cd52ede097687af9610f2af1e25f10',
}
TERMS = ['Resource', 'Resource Boundary', 'Resource Value', 'Unit Of Measure',
         'Power Metric', 'Power Metric Value', 'Current Flow Direction',
         'Interval Start DateTime', 'Interval End Date Time', 'Interval Duration',
         'Energy Generation Technology', 'Energy Storage Technology',
         'Emission Gas Type', 'Emission Boundary', 'Emissions Factor',
         'Emissions Factor Source', 'Emissions Intensity', 'Emissions Flow Intensity', 'Input Voltage']
OPTION_SELECTIONS = {
    'Resource': ['Electricity'], 'Resource Boundary': ['Site', 'Source'],
    'Power Metric': ['Power', 'Voltage', 'Current', 'Frequency', 'Power factor'],
    'Unit Of Measure': ['W', 'kW', 'Wh', 'kWh', 'V', 'A', 'Hz', 'kg'],
    'Energy Generation Technology': ['Photovoltaic'], 'Energy Storage Technology': ['Battery'],
    'Emission Gas Type': ['CO2', 'CO2e'], 'Current Flow Direction': ['Forward', 'Reverse', 'Unknown'],
}
PROHIBITED_EQUIVALENCES = {
    'Input Voltage': 'LIGHTING_SYSTEM_RATING_NOT_A_PCC_VOLTAGE_MAPPING',
    'Emissions Intensity': 'PREMISES_EMISSIONS_PER_FLOOR_AREA_NOT_GCO2E_PER_KWH',
    'Emissions Flow Intensity': 'WATER_WASTEWATER_EMISSIONS_PER_PLANT_FLOW_NOT_GCO2E_PER_KWH',
}


def xml(data):
    if len(data) > 5_000_000 or re.search(br'<!DOCTYPE|<!ENTITY', data, re.I):
        raise ValueError('Unsupported external/entity-bearing or oversized XML')
    return ET.fromstring(data)


def load(source_dir):
    data = {}
    for name, expected in PINS.items():
        value = (source_dir / name).read_bytes()
        if len(value) > 5_000_000 or hashlib.sha256(value).hexdigest() != expected:
            raise ValueError('Pinned source mismatch: ' + name)
        data[name] = value
    return data


def render(source_dir):
    raw = load(source_dir)
    nodes = list(xml(raw['bedes_online_dictionary_uuid-terms.xml']))
    lists = list(xml(raw['bedes_online_dictionary_uuid-lo.xml']))
    terms = {n.findtext('Term'): n for n in nodes}
    if len(terms) != len(nodes):
        raise ValueError('Duplicate BEDES term names require explicit disambiguation')
    selected = []
    for name in TERMS:
        n = terms[name]
        selected.append({'name': name, 'uuid': n.findtext('Content-UUID'),
                         'url': n.findtext('URL'), 'dataType': n.findtext('Data-Type'),
                         'sourceUnit': n.findtext('Unit-of-Measure'),
                         'useRestriction': PROHIBITED_EQUIVALENCES.get(name, 'EXPLICIT_CONTEXT_UNITS_AND_REVIEW_REQUIRED')})
    options = []
    for name, values in OPTION_SELECTIONS.items():
        parent = terms[name].findtext('Content-UUID')
        matches = [n for n in lists if n.findtext('Related-Term-UUID') == parent and n.findtext('List-Option') in values]
        if {n.findtext('List-Option') for n in matches} != set(values):
            raise ValueError('Missing selected list option: ' + name)
        options.extend({'term': name, 'termUuid': parent, 'value': n.findtext('List-Option'),
                        'uuid': n.findtext('Content-UUID')} for n in matches)
    csvs = {name: list(csv.DictReader(io.StringIO(raw[name].decode('utf-8-sig'))))
            for name in ['bedes-mappings-terms.csv', 'bedes-mappings-enumerations.csv']}
    summary = {}
    for name, rows in csvs.items():
        summary[name] = {'rows': len(rows),
            'rowsWithBedesUuid': sum(bool(r['bedes_content_uuid']) for r in rows),
            'rowsWithLiteralIeeeOrIecReference': sum(bool(re.search(r'\bIEEE\b|\bIEC\b', json.dumps(r))) for r in rows)}
    paths = []
    fields = {'InputVoltage', 'ResourceBoundary', 'EmissionsFactor', 'EmissionsFactorSource',
              'EnergyStorageTechnology', 'PhotovoltaicSystemMaximumPowerOutput', 'PhotovoltaicSystemInverterEfficiency'}
    for record, row in enumerate(csvs['bedes-mappings-terms.csv'], start=1):
        if row['attribute_name'] in fields:
            paths.append({'csvRecordOrdinal': record, 'attribute': row['attribute_name'],
                          'path': row['attribute_path'], 'upstreamBedesUuid': row['bedes_content_uuid'] or None,
                          'upstreamMatchType': row['match_type'], 'semanticQualification': 'REVIEW_REQUIRED_NOT_INFERRED_FROM_MATCH_TYPE'})
    return {'schemaVersion': '1.0.0', 'kind': 'BEDES_ATTRIBUTE_METRIC_SOURCE_AUDIT',
        'status': 'PINNED_FACTS_AND_DRAFT_COMPOSITES_NOT_ADMITTED_MAPPING',
        'sources': {'bedesVersion': '2.5', 'buildingSyncVersion': '2.7.0',
                    'mappingRepository': 'https://github.com/BuildingSync/BuildingSync-website',
                    'mappingCommit': WEBSITE_COMMIT, 'schemaCommit': SCHEMA_COMMIT,
                    'sha256': PINS, 'dictionarySnapshotAuthority': 'PUBLISHED_BUILDINGSYNC_MAPPING_INPUT_NOT_ASSERTED_LATEST_BEDES'},
        'dictionaryCounts': {'terms': len(nodes), 'listOptions': len(lists)},
        'mappingTableObservations': summary, 'selectedTerms': selected, 'selectedListOptions': options,
        'selectedBuildingSyncPaths': paths,
        'electricalQuantityRecipe': {'components': ['Power Metric', 'Power Metric Value', 'Unit Of Measure'],
            'examples': [{'metric': m, 'unit': u} for m, u in [('Power','W'),('Voltage','V'),('Current','A'),('Frequency','Hz')]],
            'status': 'PROJECT_COMPOSITE_REQUIRES_ASSET_BOUNDARY_TIME_QUALITY_AND_NATIVE_POINT_BINDING'},
        'electricityCarbonIntensityRecipe': {'components': ['Resource', 'Resource Value', 'Unit Of Measure', 'Emission Gas Type', 'Emissions Factor', 'Emissions Factor Source'],
            'requiredResource': 'Electricity', 'requiredGasBasis': 'CO2e', 'targetUnit': 'gCO2e/kWh',
            'additionalRequiredContext': ['electricalBoundary','region','interval','timezone','method','factorDenominatorUnit','factorVintageAndVersion','quality','uncertainty','storageAndExportTreatment'],
            'sourceUnitUnknownIsNotTargetUnit': True, 'readyForComputation': False},
        'normativeIeeeIecEquivalenceVerified': False, 'upstreamMappingIsIndependentSemanticApproval': False,
        'rawWebsiteSourcesRedistributed': False, 'ragIndexed': False, 'behavioralCasesRun': 0,
        'controlAction': 'DENY', 'domainAdmission': 'NOT_PERFORMED'}


def check(root=ROOT):
    try:
        d = json.loads((root / 'assets/bedes-attribute-map.json').read_text())
        if d['sources']['sha256'] != PINS or d['sources']['mappingCommit'] != WEBSITE_COMMIT or d['sources']['schemaCommit'] != SCHEMA_COMMIT:
            raise ValueError('BEDES source pins changed')
        for name in ['BuildingSync.xsd', 'LICENSE.md']:
            if hashlib.sha256((root / 'intake/building-data' / name).read_bytes()).hexdigest() != PINS[name]:
                raise ValueError('Retained schema/license source changed')
        if d['sources']['bedesVersion'] != '2.5' or d['sources']['buildingSyncVersion'] != '2.7.0':
            raise ValueError('Dictionary/schema version must match the pinned mapping cohort')
        names = [t['name'] for t in d['selectedTerms']]
        if len(names) != len(TERMS) or set(names) != set(TERMS):
            raise ValueError('Missing/duplicate selected BEDES term')
        for t in d['selectedTerms']:
            if not re.fullmatch(r'[0-9a-f-]{36}', t['uuid']) or t['url'] != 'https://bedes.lbl.gov/node/' + t['uuid']:
                raise ValueError('Invalid term identity locator')
            if t['useRestriction'] != PROHIBITED_EQUIVALENCES.get(t['name'], 'EXPLICIT_CONTEXT_UNITS_AND_REVIEW_REQUIRED'):
                raise ValueError('BEDES semantic context was lost')
        for key in ['normativeIeeeIecEquivalenceVerified','upstreamMappingIsIndependentSemanticApproval','rawWebsiteSourcesRedistributed','ragIndexed']:
            if d[key] is not False:
                raise ValueError('Unsupported source/mapping authority claim')
        recipe = d['electricityCarbonIntensityRecipe']
        if recipe['readyForComputation'] is not False or recipe['sourceUnitUnknownIsNotTargetUnit'] is not True or recipe['targetUnit'] != 'gCO2e/kWh':
            raise ValueError('Unqualified carbon-unit/computation claim')
        if set(recipe['additionalRequiredContext']) != {'electricalBoundary','region','interval','timezone','method','factorDenominatorUnit','factorVintageAndVersion','quality','uncertainty','storageAndExportTreatment'}:
            raise ValueError('Carbon composite lost a required qualifier')
        if d['behavioralCasesRun'] != 0 or d['controlAction'] != 'DENY' or d['domainAdmission'] != 'NOT_PERFORMED':
            raise ValueError('Mapping audit cannot establish execution/admission')
        return []
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [str(e)]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path)
    p.add_argument('--write', action='store_true')
    a = p.parse_args()
    if a.write and not a.source_dir:
        p.error('--write requires the pinned source cache')
    if a.source_dir:
        expected = render(a.source_dir)
        if a.write:
            (ROOT / 'assets/bedes-attribute-map.json').write_text(json.dumps(expected, indent=2) + '\n')
        elif json.loads((ROOT / 'assets/bedes-attribute-map.json').read_text()) != expected:
            raise SystemExit('BEDES mapping audit differs from pinned sources')
    errors = check()
    print(json.dumps({'result': 'FAIL' if errors else 'PASS', 'fullSourceReplay': bool(a.source_dir), 'errors': errors}))
    raise SystemExit(bool(errors))
