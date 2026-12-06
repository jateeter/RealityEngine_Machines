#!/usr/bin/env python3
"""Derive selected W02 payload discrepancies from unchanged, pinned private XML."""
import argparse
import json
from pathlib import Path
from inventory_oasis_wire import ROOT, XS, WSDL, inventory, parse, qname

PREFIX = 'docs.oasis-open.org/energyinterop/ei/v1.0/os/'
TARGETS = [
    ('Quote', 'DistributeQuote', 'eiDistributeQuote', '7.2; Table 7-3', [82]),
    ('Tender', 'DistributeTender', 'eiDistributeTender', '7.2; Table 7-2', [82]),
    ('Event', 'RequestPendingEvent', 'eiRequestPendingEvent', '9; 9.2.3', [98, 102]),
    ('Event', 'ReplyPendingEvent', 'eiReplyPendingEvent', '9; 9.2; 9.2.3', [98, 101, 102]),
    ('Event', 'RequestEvent', 'eiRequestEvent', '9; 9.2.3', [98, 102]),
    ('Event', 'ReplyEvent', 'eiReplyEvent', '9; 9.2.3', [98, 102]),
    ('Event', 'DistributeEvent', 'eiDistributeEvent', '9; Table 9-1', [98]),
]


def build(catalog_root, report):
    source = Path(catalog_root).resolve()
    inspected = inventory(source, report, json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text()))
    trees = {}
    for rel in ['xsd/EiPayloads.xsd', 'xsd/EIClasses.xsd'] + ['wsdl/EnergyInterop-'+s+'.wsdl' for s in ['Quote', 'Tender', 'Event']]:
        trees[rel] = parse((source/(PREFIX+rel)).read_bytes())
    payload, contexts = trees['xsd/EiPayloads.xsd']
    types = {}
    for node in payload.findall('{' + XS + '}complexType'):
        sequence = node.find('{' + XS + '}sequence')
        if sequence is None:
            continue
        fields = []
        for element in sequence:
            if element.tag != '{' + XS + '}element':
                continue
            fields.append({'element': qname(element.get('ref'), contexts[element]),
                           'minOccurs': int(element.get('minOccurs', '1')),
                           'maxOccurs': element.get('maxOccurs', '1')})
        types['{' + payload.get('targetNamespace') + '}' + node.get('name')] = fields

    rows = []
    for service, operation, intended, clause, pages in TARGETS:
        rel = 'wsdl/EnergyInterop-'+service+'.wsdl'; tree, ns = trees[rel]
        inline = {}
        for schema in tree.iter('{' + XS + '}schema'):
            for element in schema.findall('{' + XS + '}element'):
                inline['{' + schema.get('targetNamespace') + '}' + element.get('name')] = qname(element.get('type'), ns[element])
        intended_qname = '{' + tree.get('targetNamespace') + '}' + intended
        intended_type = inline[intended_qname]
        matches = [o for o in inspected['operations'] if o['source'] == PREFIX+rel and o['name'] == operation]
        if len(matches) > 1:
            raise ValueError('Ambiguous operation')
        actual_message = matches[0]['messages'][0]['element'] if matches else None
        actual_type = inline[actual_message] if actual_message else None
        status = 'NO_INTERFACE_OPERATION' if not matches else 'MESSAGE_QNAME_DIFFERS' if actual_message != intended_qname else 'DECLARATIONS_ALIGNED'
        rows.append({'service': service, 'operation': operation, 'proseReference': {'clause': clause, 'pages': pages},
                     'wsdlSource': PREFIX+rel, 'proseAssociatedMessage': intended_qname,
                     'proseAssociatedType': intended_type, 'actualInputMessage': actual_message,
                     'actualInputType': actual_type, 'messagePattern': matches[0]['pattern'] if matches else None,
                     'associatedFields': types[intended_type], 'actualFields': types[actual_type] if actual_type else None,
                     'fieldShapeEqual': types[actual_type] == types[intended_type] if actual_type else None,
                     'bindings': [b['name'] for b in inspected['bindings'] if b['source'] == PREFIX+rel],
                     'disposition': status, 'wireExecution': 'NOT_RUN', 'fullConformanceQualified': False})
    qualified, ns = trees['xsd/EIClasses.xsd']
    qtype = qualified.find("{"+XS+"}complexType[@name='QualifiedEventIDType']")
    fields = [{'element': qname(e.get('ref'), ns[e]), 'minOccurs': int(e.get('minOccurs', '1')),
               'maxOccurs': e.get('maxOccurs', '1')}
              for e in qtype.find('{' + XS + '}sequence') if e.tag == '{'+XS+'}element']
    return {'kind': 'W02_OPERATION_PAYLOAD_RECONCILIATION_NOT_WIRE_CONFORMANCE',
            'sourcePDFSHA256': json.loads((ROOT/'assets/transactive-source-baseline.json').read_text())['sources'][0]['sha256'],
            'archiveSHA256': inspected['archiveSHA256'], 'rows': rows, 'qualifiedEventIDFields': fields,
            'bindingLaneCount': sum(len(r['bindings']) for r in rows),
            'interpretation': 'Preserve authoritative declarations; hold ambiguous operations and full-conformance claims pending applicable normative disposition.',
            'requestShapeEqualityDoesNotProveSemanticEquivalence': True,
            'applicablePostOSErratumVerified': False, 'sourceBytesModified': False,
            'schemaValidationExecuted': False, 'peerExecution': False,
            'ownerAcceptance': 'PENDING', 'fullConformance': False, 'domainAdmission': False}


def check(root=ROOT):
    """Check published structural facts against separately pinned inventory metadata."""
    root = Path(root)
    result = json.loads((root/'acceptance/oasis-w02-reconciliation.json').read_text())
    inv = json.loads((root/'acceptance/oasis-wire-inventory.json').read_text())
    errors = []
    if any(result[k] is not False for k in ['fullConformance','peerExecution','schemaValidationExecuted','domainAdmission','sourceBytesModified']) or result['ownerAcceptance'] != 'PENDING':
        errors.append('Static reconciliation cannot establish protocol/schema conformance')
    if result['archiveSHA256'] != inv['archiveSHA256']:
        errors.append('Archive baseline mismatch')
    if len(result['rows']) != len(TARGETS) or [(r['service'],r['operation']) for r in result['rows']] != [(t[0],t[1]) for t in TARGETS]:
        errors.append('Selected operation coverage drift')
    for row in result['rows']:
        match = [o for o in inv['operations'] if o['source'] == row['wsdlSource'] and o['name'] == row['operation']]
        expected = match[0]['messages'][0]['element'] if match else None
        bindings = [b['name'] for b in inv['bindings'] if b['source'] == row['wsdlSource']]
        if row['actualInputMessage'] != expected or row['wireExecution'] != 'NOT_RUN' or row['fullConformanceQualified'] is not False or row['bindings'] != bindings:
            errors.append('Pinned WSDL input/claim drift: '+row['operation'])
    if result['bindingLaneCount'] != sum(len(r['bindings']) for r in result['rows']):
        errors.append('Binding lane denominator drift')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog-root', type=Path)
    parser.add_argument('--catalog-report', type=Path)
    args = parser.parse_args()
    if args.catalog_root and args.catalog_report:
        print(json.dumps(build(args.catalog_root, json.loads(args.catalog_report.read_text())), indent=2))
    elif args.catalog_root or args.catalog_report:
        parser.error('Both private catalog arguments required')
    else:
        errors = check(); print(json.dumps({'kind': 'W02_RECONCILIATION_INTEGRITY_ONLY', 'errors': errors}))
        raise SystemExit(bool(errors))
