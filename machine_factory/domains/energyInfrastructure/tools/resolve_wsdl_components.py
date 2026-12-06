#!/usr/bin/env python3
"""Bounded EI WSDL component-reference check, not a complete WSDL processor."""
import argparse
import json
from pathlib import Path
from inventory_oasis_wire import WSDL, ROOT, inventory, parse, qname
from probe_xsd11 import bounded_xml, deny_network


def resolve(documents):
    """Resolve the locally declared EI subset; refuse unsupported WSDL composition."""
    interfaces, bindings, services = {}, {}, []
    operation_count = 0
    for source, data in documents:
        tree, scopes = parse(data)
        if tree.tag != '{'+WSDL+'}description':
            raise ValueError('WSDL 2.0 description required')
        ns = tree.get('targetNamespace')
        if not ns:
            raise ValueError('Missing target namespace')
        if tree.findall('{'+WSDL+'}import') or tree.findall('{'+WSDL+'}include'):
            raise ValueError('WSDL composition not supported by bounded checker')
        for kind, target in [('interface', interfaces), ('binding', bindings)]:
            for node in tree.findall('{'+WSDL+'}'+kind):
                name = node.get('name')
                if not name:
                    raise ValueError('Missing component name')
                key = qname(name, {'': ns})
                if key in target:
                    raise ValueError('Duplicate WSDL component')
                target[key] = (source, node, scopes)
        for node in tree.findall('{'+WSDL+'}service'):
            services.append((source, node, scopes))
    operations = {}
    for key, (_, node, scopes) in interfaces.items():
        if node.get('extends'):
            raise ValueError('Interface inheritance not supported by bounded checker')
        names = set()
        for op in node.findall('{'+WSDL+'}operation'):
            if not op.get('name'):
                raise ValueError('Missing operation name')
            name = qname(op.get('name'), {'': key[1:].split('}')[0]})
            if name in names:
                raise ValueError('Duplicate interface operation')
            names.add(name)
        operations[key] = names
        operation_count += len(names)
    resolved_bindings = []
    for key, (source, node, scopes) in bindings.items():
        interface = qname(node.get('interface'), scopes[node])
        if interface not in interfaces:
            raise ValueError('Binding interface unresolved')
        seen = set()
        for op in node.findall('{'+WSDL+'}operation'):
            ref = qname(op.get('ref'), scopes[op])
            if ref not in operations[interface]:
                raise ValueError('Binding operation outside selected interface')
            if ref in seen:
                raise ValueError('Duplicate binding operation')
            seen.add(ref)
        resolved_bindings.append({'source': source, 'binding': key, 'interface': interface,
                                  'operationReferences': sorted(seen),
                                  'interfaceOperationsNotExplicitlyBound': sorted(operations[interface]-seen)})
    endpoints = []
    for source, service, scopes in services:
        interface = qname(service.get('interface'), scopes[service])
        if interface not in interfaces:
            raise ValueError('Service interface unresolved')
        names = set()
        for endpoint in service.findall('{'+WSDL+'}endpoint'):
            name = endpoint.get('name')
            if not name or name in names:
                raise ValueError('Missing or duplicate endpoint name')
            names.add(name)
            binding = qname(endpoint.get('binding'), scopes[endpoint])
            if binding not in bindings:
                raise ValueError('Endpoint binding unresolved')
            _, node, contexts = bindings[binding]
            if qname(node.get('interface'), contexts[node]) != interface:
                raise ValueError('Endpoint binding/service interface mismatch')
            endpoints.append({'source': source, 'name': name, 'binding': binding,
                              'addressDeclared': bool(endpoint.get('address'))})
    return {'kind': 'BOUNDED_WSDL_REFERENCE_CHECK_NOT_QUALIFICATION',
            'documents': len(documents), 'interfaces': len(interfaces),
            'interfaceOperations': operation_count, 'bindings': resolved_bindings, 'endpoints': endpoints,
            'wsdlProcessorQualified': False, 'fullConformance': False, 'domainAdmission': False}


def run(catalog_root, report_path):
    root = Path(catalog_root).resolve()
    report = json.loads(Path(report_path).read_text())
    audit = json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text())
    attempts = []
    with deny_network(attempts):
        checked = inventory(root, report, audit)
        documents = [(a['path'], bounded_xml(root/a['path'])) for a in checked['artifacts']
                     if a['path'].endswith('.wsdl')]
        result = resolve(documents)
    result['networkAttempts'] = attempts
    result['artifactCount'] = checked['artifactCount']
    result['archiveSHA256'] = audit['archiveSHA256']
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog-root', required=True, type=Path)
    p.add_argument('--catalog-report', required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(run(a.catalog_root, a.catalog_report), indent=2))
