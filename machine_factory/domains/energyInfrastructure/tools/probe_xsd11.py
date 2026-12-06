#!/usr/bin/env python3
"""Bounded XSD 1.1 component probe; never whole-EI/WSDL qualification."""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.metadata
import io
import json
from email.message import Message
from pathlib import Path
import re
import socket
import sys
from unittest.mock import patch
from urllib.parse import urljoin, urlsplit
from urllib.request import OpenerDirector
from urllib.response import addinfourl
import warnings
import xml.etree.ElementTree as ET

from inventory_oasis_wire import inventory, ROOT

XSD = 'http://www.w3.org/2001/XMLSchema'
XINCLUDE = 'http://www.w3.org/2001/XInclude'
PINS = {'xmlschema': '4.3.2', 'elementpath': '5.1.4'}


def bounded_xml(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('Bounded regular XML file required')
    data = path.read_bytes()
    text = data.decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)\b', text, re.I):
        raise ValueError('DTD/entity refused')
    if any(e.tag == '{'+XINCLUDE+'}include' for e in ET.fromstring(text).iter()):
        raise ValueError('XInclude refused')
    return data


class PinnedResolver:
    """Resolve exact approved identifiers to verified files, with no fallback."""
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.mapping = {}
        self.trace = []
        self.refusals = []
        self.relative_references = set()

    def add_relative(self, identifier):
        parts = urlsplit(identifier)
        if parts.scheme or parts.netloc or identifier.startswith('/'):
            raise ValueError('Explicit relative reference required')
        self.relative_references.add(identifier)

    def add(self, identifier, path, digest):
        path = Path(path).absolute()
        if path.is_symlink() or not path.resolve().is_relative_to(self.root):
            raise ValueError('Resolver path escape')
        bounded_xml(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Resolver digest mismatch')
        record = (path, digest)
        if identifier in self.mapping and self.mapping[identifier] != record:
            raise ValueError('Ambiguous resolver alias')
        if len(self.mapping) >= 4096:
            raise ValueError('Resolver alias bound')
        self.mapping[identifier] = record

    def __call__(self, identifier):
        # The library maps before base-URL resolution. Retain only declared
        # relative references here; PinnedOpener verifies the final absolute URL.
        if identifier in self.relative_references:
            return identifier
        if identifier not in self.mapping:
            self.refusals.append(str(identifier)[:512])
            raise ValueError('Unlisted resource refused')
        path, digest = self.mapping[identifier]
        if path.is_symlink() or not path.resolve().is_relative_to(self.root):
            raise ValueError('Resolver path changed')
        if hashlib.sha256(bounded_xml(path)).hexdigest() != digest:
            raise ValueError('Resolver source changed')
        self.trace.append({'identifier': identifier, 'sha256': digest})
        return path.as_uri()


class PinnedOpener(OpenerDirector):
    """Serve checked bytes only after the library has resolved the source base."""
    def __init__(self, resolver):
        super().__init__()
        self.resolver = resolver

    def open(self, fullurl, data=None, timeout=None):
        identifier = fullurl.full_url if hasattr(fullurl, 'full_url') else fullurl
        if data is not None or identifier not in self.resolver.mapping:
            raise ValueError('Unlisted final resource refused')
        resolved = self.resolver(identifier)
        path, digest = self.resolver.mapping[identifier]
        content = bounded_xml(path)
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError('Final resource digest mismatch')
        headers = Message(); headers['Content-Type'] = 'application/xml'
        return addinfourl(io.BytesIO(content), headers, resolved, 200)


@contextmanager
def deny_network(attempts):
    def refuse(*args, **kwargs):
        attempts.append('NETWORK_ATTEMPT_REFUSED')
        raise OSError('Network disabled for XSD component probe')
    with patch.object(socket, 'create_connection', refuse), patch.object(socket, 'getaddrinfo', refuse), \
            patch.object(socket.socket, 'connect', refuse), patch.object(socket.socket, 'connect_ex', refuse):
        yield


def fixture_files(output):
    output = Path(output)
    fixtures = {
        'assert.xsd': '<xs:schema xmlns:xs="'+XSD+'"><xs:element name="window"><xs:complexType><xs:attribute name="start" type="xs:integer" use="required"/><xs:attribute name="end" type="xs:integer" use="required"/><xs:assert test="@start le @end"/></xs:complexType></xs:element></xs:schema>',
        'positive.xml': '<window start="1" end="2"/>',
        'assert-negative.xml': '<window start="3" end="2"/>',
        'missing.xml': '<window start="1"/>',
        'type-negative.xml': '<window start="wrong" end="2"/>',
        'namespace-negative.xml': '<window xmlns="urn:foreign" start="1" end="2"/>',
        'malformed-negative.xml': '<window start="1" end="2">',
        'entity-negative.xml': '<!DOCTYPE window [<!ENTITY x "value">]><window start="1" end="2"/>',
        'xinclude-negative.xml': '<window xmlns:xi="'+XINCLUDE+'"><xi:include href="unlisted.xml"/></window>',
        'a.xsd': '<xs:schema xmlns:xs="'+XSD+'" targetNamespace="urn:shared"><xs:simpleType name="A"><xs:restriction base="xs:integer"/></xs:simpleType></xs:schema>',
        'b.xsd': '<xs:schema xmlns:xs="'+XSD+'" targetNamespace="urn:shared"><xs:simpleType name="B"><xs:restriction base="xs:string"/></xs:simpleType></xs:schema>',
        'imports.xsd': '<xs:schema xmlns:xs="'+XSD+'" xmlns:s="urn:shared"><xs:import namespace="urn:shared" schemaLocation="a.xsd"/><xs:import namespace="urn:shared" schemaLocation="b.xsd"/><xs:element name="pair"><xs:complexType><xs:sequence><xs:element name="a" type="s:A"/><xs:element name="b" type="s:B"/></xs:sequence></xs:complexType></xs:element></xs:schema>',
        'pair.xml': '<pair><a>3</a><b>text</b></pair>',
        'missing-import.xsd': '<xs:schema xmlns:xs="'+XSD+'"><xs:import namespace="urn:missing" schemaLocation="absent.xsd"/><xs:element name="one" type="xs:string"/></xs:schema>',
    }
    output.mkdir(mode=0o700)
    for name, text in fixtures.items():
        (output/name).write_text(text)
    return fixtures


def run(output, catalog_root=None, catalog_report=None):
    # Delayed import: installation is explicitly owner-approved outside this tool.
    import xmlschema
    from xmlschema.loaders import LocationSchemaLoader
    for name, expected in PINS.items():
        if importlib.metadata.version(name) != expected:
            raise ValueError('Pinned validator dependency version required')
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('New private probe directory required')
    output.mkdir(mode=0o700)
    fixture_root = output/'fixtures'
    fixtures = fixture_files(fixture_root)
    resolver = PinnedResolver(fixture_root)
    for name in fixtures:
        path = fixture_root/name
        if name.endswith('.xsd'):
            resolver.add(path.as_uri(), path, hashlib.sha256(path.read_bytes()).hexdigest())
            resolver.add_relative(name)
    options = dict(validation='strict', allow='local', defuse='always', use_fallback=False,
                   loader_class=LocationSchemaLoader, uri_mapper=resolver, opener=PinnedOpener(resolver), use_cache=False)
    results, attempts, compilation = [], [], []
    def exercise(name, function, reject=False):
        try:
            function()
        except (ValueError, OSError, ET.ParseError, xmlschema.XMLSchemaException, Warning) as error:
            results.append({'case': name, 'result': 'PASS' if reject else 'FAIL',
                            'expected': 'REJECT' if reject else 'ACCEPT', 'actual': 'REJECT',
                            'error': type(error).__name__+': '+str(error)[:500]})
        else:
            results.append({'case': name, 'result': 'FAIL' if reject else 'PASS',
                            'expected': 'REJECT' if reject else 'ACCEPT', 'actual': 'ACCEPT'})
    with deny_network(attempts), warnings.catch_warnings():
        warnings.simplefilter('error', xmlschema.XMLSchemaImportWarning)
        warnings.simplefilter('error', xmlschema.XMLSchemaIncludeWarning)
        schema = xmlschema.XMLSchema11((fixture_root/'assert.xsd').as_uri(), **options)
        for name, reject in [('positive.xml',False),('assert-negative.xml',True),('missing.xml',True),
                             ('type-negative.xml',True),('namespace-negative.xml',True),
                             ('malformed-negative.xml',True),
                             ('entity-negative.xml',True),('xinclude-negative.xml',True)]:
            exercise(name, lambda n=name: schema.validate(bounded_xml(fixture_root/n)), reject)
        exercise('xsd10-must-reject-assertion', lambda: xmlschema.XMLSchema10((fixture_root/'assert.xsd').as_uri(), **options), True)
        exercise('same-namespace-multiple-imports', lambda: xmlschema.XMLSchema11((fixture_root/'imports.xsd').as_uri(), **options).validate(bounded_xml(fixture_root/'pair.xml')))
        exercise('missing-import', lambda: xmlschema.XMLSchema11((fixture_root/'missing-import.xsd').as_uri(), **options), True)
        if catalog_root is not None:
            report = json.loads(Path(catalog_report).read_text())
            audit = json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text())
            inspected = inventory(catalog_root, report, audit)
            private = Path(catalog_root).resolve(); actual = PinnedResolver(private)
            by_url = {a['url']: a for a in report['artifacts']}
            for row in report['artifacts']:
                path = private/row['relativePath']
                actual.add(row['url'], path, row['sha256'])
                actual.add(path.as_uri(), path, row['sha256'])
            for edge in report['edges']:
                if 'resolved' not in edge:
                    continue
                row = by_url[edge['resolved']]; path = private/row['relativePath']
                normalized = edge['location'].replace('\\','/')
                if not urlsplit(normalized).scheme and not urlsplit(normalized).netloc:
                    actual.add_relative(edge['location'])
                    actual.add_relative(normalized)
                source_row = by_url[edge['source']]
                for alias in [urljoin(edge['source'],normalized), urljoin((private/source_row['relativePath']).as_uri(),normalized)]:
                    actual.add(alias,path,row['sha256'])
            for artifact in inspected['artifacts']:
                if not artifact['path'].startswith('docs.oasis-open.org/energyinterop/ei/v1.0/os/xsd/'):
                    continue
                try:
                    xmlschema.XMLSchema11((private/artifact['path']).as_uri(), **{**options, 'uri_mapper': actual, 'opener':PinnedOpener(actual)})
                except (ValueError,OSError,xmlschema.XMLSchemaException,Warning) as error:
                    compilation.append({'schema':artifact['path'],'result':'BLOCKED','error':type(error).__name__+': '+str(error)[:2000], 'refusedIdentifiers':actual.refusals[:]})
                else:
                    compilation.append({'schema':artifact['path'],'result':'COMPILED_NOT_QUALIFIED'})
    result = {'kind':'XSD11_BOUNDED_COMPONENT_PROBE_NOT_FULL_QUALIFICATION','versions':PINS,
              'pythonVersion':sys.version.split()[0],
              'pythonExecutableSHA256':hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
              'results':results,'networkAttempts':attempts,'catalogCompilation':compilation,
              'componentProbePass': bool(results) and all(r['result']=='PASS' for r in results) and not attempts,
              'validatorQualified':False,'schemaClosureApproved':False,'fullConformance':False,'domainAdmission':False}
    (output/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def check(root=ROOT):
    """Check the retained bounded result without importing the external validator."""
    root=Path(root)
    actual=json.loads((root/'acceptance/oasis-w04-xsd11-component.json').read_text())
    selected=json.loads((root/'acceptance/oasis-w04-validator-selection.json').read_text())
    errors=[]
    if actual['versions'] != PINS or actual['python'] != selected['python']['version']:
        errors.append('Validator runtime pin drift')
    cases=actual['componentCases']
    if len(cases)!=11 or len({r['case'] for r in cases})!=11 or not all(r['result']=='PASS' and r['expected']==r['actual'] for r in cases):
        errors.append('Bounded component outcome drift')
    if actual['componentProbePass'] is not True or actual['networkAttempts']:
        errors.append('Component/network guard result drift')
    if any(actual[k] is not False for k in ['validatorQualified','schemaClosureApproved','wsdlQualified','fullConformance','domainAdmission']) or actual['ownerAcceptance']!='PENDING':
        errors.append('Component evidence cannot grant full qualification or admission')
    if actual['probeRunnerSHA256']!=hashlib.sha256((root/'tools/probe_xsd11.py').read_bytes()).hexdigest():
        errors.append('Retained probe source drift')
    for pin in selected['packages']:
        rows=[r for r in actual['installedPackages'] if r['name']==pin['name']]
        if len(rows)!=1 or rows[0]['version']!=pin['version'] or rows[0]['wheelSHA256']!=pin['sha256']:
            errors.append('Installed wheel pin drift')
    return errors


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--catalog-root',type=Path)
    parser.add_argument('--catalog-report',type=Path)
    args=parser.parse_args()
    if bool(args.catalog_root) != bool(args.catalog_report):
        parser.error('Both catalog arguments required')
    result=run(args.output,args.catalog_root,args.catalog_report)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['componentProbePass'] and all(r['result']=='COMPILED_NOT_QUALIFIED' for r in result['catalogCompilation']) else 2)
