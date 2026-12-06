#!/usr/bin/env python3
"""Inspect hash-pinned private EI artifacts; never validate or grant conformance."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
XS = 'http://www.w3.org/2001/XMLSchema'
WSDL = 'http://www.w3.org/ns/wsdl'
SOAP = WSDL + '/soap'
QNAME_ATTRIBUTES = {'type', 'base', 'ref', 'itemType', 'substitutionGroup'}


def parse(data):
    text = data.decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)\b', text, re.I):
        raise ValueError('DTD/entity declaration refused')
    contexts, stack, pending = {}, [], {}
    for event, value in ET.iterparse(io.StringIO(text), events=('start-ns', 'start', 'end')):
        if event == 'start-ns':
            pending[value[0]] = value[1]
        elif event == 'start':
            scope = dict(stack[-1]) if stack else {'xml': 'http://www.w3.org/XML/1998/namespace'}
            scope.update(pending); pending = {}
            stack.append(scope); contexts[value] = scope
        else:
            stack.pop()
    return next(iter(contexts)), contexts


def qname(value, scope):
    if not value or value == '#any':
        return value
    parts = value.split(':')
    if len(parts) > 2 or any(not re.fullmatch(r'[A-Za-z_][\w.-]*', p) for p in parts):
        raise ValueError('Invalid QName')
    prefix, local = parts if len(parts) == 2 else ('', parts[0])
    if prefix and prefix not in scope:
        raise ValueError('Undeclared QName prefix')
    return '{' + scope.get(prefix, '') + '}' + local


def inventory(catalog_root, report, audit):
    catalog_root = Path(catalog_root).resolve()
    if not 1 <= len(report.get('artifacts', [])) <= 150 or report.get('artifactCount') != len(report.get('artifacts', [])):
        raise ValueError('Artifact count mismatch')
    expected = {a['path']: a['sha256'] for a in audit['artifacts']}
    base = 'docs.oasis-open.org/energyinterop/ei/v1.0/os/'
    documents, artifacts, seen = [], [], set()
    for row in sorted(report['artifacts'], key=lambda r: r['relativePath']):
        rel = row['relativePath']; parts = PurePosixPath(rel)
        if parts.is_absolute() or '\\' in rel or '..' in parts.parts or rel in seen:
            raise ValueError('Unsafe or duplicate artifact path')
        seen.add(rel)
        path = catalog_root / rel
        if path.is_symlink() or not path.resolve().is_relative_to(catalog_root) or not path.is_file():
            raise ValueError('Artifact escapes catalog or is unavailable')
        if path.stat().st_size > 2 * 1024 * 1024:
            raise ValueError('Artifact size limit')
        data = path.read_bytes(); sha = hashlib.sha256(data).hexdigest()
        if sha != row['sha256']:
            raise ValueError('Artifact digest mismatch')
        if rel.startswith(base) and expected.get(rel[len(base):]) != sha:
            raise ValueError('Official artifact differs from pinned archive audit')
        tree, contexts = parse(data)
        if tree.tag not in {'{' + XS + '}schema', '{' + WSDL + '}description'}:
            raise ValueError('Expected XSD or WSDL 2.0')
        documents.append((rel, tree, contexts))
        artifacts.append({'path': rel, 'sha256': sha, 'targetNamespace': tree.get('targetNamespace')})
    if {p[len(base):] for p in seen if p.startswith(base)} != set(expected):
        raise ValueError('Incomplete official artifact set')

    definitions, references, operations, bindings, endpoints, invalid, unbound = {}, [], [], [], [], [], []
    for rel, tree, contexts in documents:
        for schema in tree.iter('{' + XS + '}schema'):
            namespace = schema.get('targetNamespace', '')
            for element in schema:
                kind = element.tag.rsplit('}', 1)[-1]
                if kind not in {'element', 'attribute', 'simpleType', 'complexType', 'group', 'attributeGroup'} or not element.get('name'):
                    continue
                family = 'type' if kind in {'simpleType', 'complexType'} else kind
                key = (family, '{' + namespace + '}' + element.get('name'))
                definitions.setdefault(key, []).append(rel)
            for element in schema.iter():
                if not element.tag.startswith('{' + XS + '}'):
                    continue
                for name, value in element.attrib.items():
                    if name not in QNAME_ATTRIBUTES | {'memberTypes'}:
                        continue
                    for token in value.split() if name == 'memberTypes' else [value]:
                        try:
                            target = qname(token, contexts[element])
                        except ValueError as error:
                            invalid.append({'source': rel, 'attribute': name, 'value': token, 'error': str(error)})
                            continue
                        kind = element.tag.rsplit('}', 1)[-1]
                        family = kind if name == 'ref' else 'element' if name == 'substitutionGroup' else 'type'
                        references.append({'source': rel, 'attribute': name, 'family': family, 'target': target})
        if tree.tag != '{' + WSDL + '}description':
            continue
        namespace = tree.get('targetNamespace', '')
        for interface in tree.findall('{' + WSDL + '}interface'):
            interface_id = '{' + namespace + '}' + interface.get('name')
            for op in interface.findall('{' + WSDL + '}operation'):
                messages = []
                for message in op:
                    if message.get('element'):
                        target = qname(message.get('element'), contexts[message])
                        messages.append({'direction': message.tag.rsplit('}', 1)[-1], 'element': target})
                        references.append({'source': rel, 'attribute': 'element', 'family': 'element', 'target': target})
                operations.append({'id': interface_id + '/' + op.get('name'), 'source': rel,
                                   'interface': interface_id, 'name': op.get('name'),
                                   'pattern': op.get('pattern'), 'messages': messages,
                                   'implementation': 'NOT_QUALIFIED', 'wireEvidence': [],
                                   'semanticReview': 'PENDING', 'proseReconciliation': 'PENDING'})
        for binding in tree.findall('{' + WSDL + '}binding'):
            bindings.append({'source': rel, 'name': binding.get('name'),
                             'interface': qname(binding.get('interface'), contexts[binding]),
                             'type': binding.get('type'), 'soapVersionAttribute': binding.get('{' + SOAP + '}version'),
                             'protocol': binding.get('{' + SOAP + '}protocol'),
                             'operations': [qname(o.get('ref'), contexts[o]) for o in binding.findall('{' + WSDL + '}operation')],
                             'qualification': 'NOT_RUN'})
        for service in tree.findall('{' + WSDL + '}service'):
            for endpoint in service.findall('{' + WSDL + '}endpoint'):
                endpoints.append({'source': rel, 'service': service.get('name'), 'name': endpoint.get('name'),
                                  'binding': qname(endpoint.get('binding'), contexts[endpoint]),
                                  'addressDeclared': bool(endpoint.get('address'))})
        declared_messages = {'{' + schema.get('targetNamespace', '') + '}' + e.get('name')
                             for schema in tree.iter('{' + XS + '}schema')
                             for e in schema.findall('{' + XS + '}element') if e.get('name')}
        used_messages = {m['element'] for o in operations if o['source'] == rel for m in o['messages']}
        unbound.extend({'source': rel, 'element': value} for value in sorted(declared_messages - used_messages))
    unresolved = sorted({(r['source'], r['family'], r['target']) for r in references
                         if r['target'] != '#any' and not r['target'].startswith('{' + XS + '}')
                         and (r['family'], r['target']) not in definitions})
    duplicates = [{'family': k[0], 'qname': k[1], 'sources': sorted(v)} for k, v in sorted(definitions.items()) if len(v) > 1]
    return {'kind': 'EI_WIRE_REQUIREMENTS_INVENTORY_NOT_CONFORMANCE', 'archiveSHA256': audit['archiveSHA256'],
            'artifactCount': len(artifacts), 'artifacts': artifacts, 'serviceDocumentCount': len({o['source'] for o in operations}),
            'operationDeclarationCount': len(operations), 'operations': operations, 'bindings': bindings, 'endpoints': endpoints,
            'globalDefinitionCount': len(definitions), 'qnameReferenceCount': len(references),
            'officialXMLArtifacts': [{'family': k[0], 'qname': k[1], 'sources': sorted(v), 'qualification': 'NOT_RUN'}
                                     for k, v in sorted(definitions.items()) if any(s.startswith(base) for s in v)],
            'inlineMessagesWithoutInterfaceOperation': unbound,
            'unresolvedReferences': [{'source': s, 'family': f, 'target': t} for s, f, t in unresolved],
            'duplicateGlobalDefinitions': duplicates,
            'invalidSchemaQNames': invalid,
            'proseCoverageComplete': False, 'schemaClosureApproved': False, 'validatorQualified': False,
            'fullConformance': False, 'ownerAcceptance': 'PENDING', 'domainAdmission': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog-root', required=True, type=Path)
    parser.add_argument('--catalog-report', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(args.catalog_root, json.loads(args.catalog_report.read_text()),
                              json.loads((ROOT / 'acceptance/oasis-archive-audit.json').read_text())), indent=2) + '\n', end='')
