#!/usr/bin/env python3
"""Build a private, offline XML catalog from explicitly hashed local artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HOSTS = {'docs.oasis-open.org', 'schemas.opengis.net', 'www.unece.org', 'www.w3.org'}
CATALOG_NS = 'urn:oasis:names:tc:entity:xmlns:xml:catalog'


def checked_url(url):
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.hostname not in HOSTS or parts.username
            or parts.password or parts.port is not None or parts.query or parts.fragment):
        raise ValueError('Only explicit approved HTTPS artifact URLs accepted')
    path = unquote(parts.path)
    if not path.startswith('/') or '\\' in path or any(p in {'.', '..'} for p in path.split('/')):
        raise ValueError('Unsafe artifact URL path')
    if not path.endswith(('.xsd', '.wsdl')):
        raise ValueError('Unsupported artifact suffix')
    return parts.hostname, path.lstrip('/')


def build(entries, output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise ValueError('A new private output directory is required')
    if output.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Upstream artifacts must remain outside the domain package')
    if not isinstance(entries, list) or not 1 <= len(entries) <= 150:
        raise ValueError('Bounded nonempty artifact map required')
    sources = {}
    targets = set()
    for entry in entries:
        if set(entry) != {'url', 'path', 'sha256'}:
            raise ValueError('Artifact requires only URL, local path and digest')
        url = entry['url']
        host, path = checked_url(url)
        target = host + '/' + path
        if url in sources or target.casefold() in targets:
            raise ValueError('Duplicate or case-ambiguous artifact identity')
        targets.add(target.casefold())
        source = Path(entry['path'])
        if not source.is_absolute() or source.is_symlink() or not source.is_file():
            raise ValueError('Explicit regular local source required')
        if source.stat().st_size > 2 * 1024 * 1024:
            raise ValueError('Artifact size limit exceeded')
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError('Artifact digest mismatch')
        text = data.decode('utf-8-sig')
        if re.search(r'<!\s*(DOCTYPE|ENTITY)\b', text, re.I):
            raise ValueError('DTD and entity declarations refused')
        tree = ET.fromstring(text)
        if tree.tag not in {'{http://www.w3.org/2001/XMLSchema}schema', '{http://www.w3.org/ns/wsdl}description'}:
            raise ValueError('Expected XSD or WSDL 2.0 root')
        sources[url] = {'data': data, 'tree': tree, 'target': target, 'sha256': entry['sha256']}
    mapping = {}
    edges = []
    for url, item in sources.items():
        destination = output / item['target']
        mapping[url] = destination
        for element in item['tree'].iter():
            if element.tag.rsplit('}', 1)[-1] not in {'import', 'include', 'redefine'}:
                continue
            location = element.get('schemaLocation') or element.get('location')
            if not location:
                continue
            normalized = location.replace('\\', '/')
            declared = urljoin(url, normalized)
            parts = urlsplit(declared)
            # Preserve legacy identifiers only when explicitly present in the
            # hashed source. Canonical HTTPS identity is for local lookup only.
            target = parts._replace(scheme='https').geturl() if parts.scheme == 'http' else declared
            candidates = [key for key in sources if key.casefold() == target.casefold()]
            edge = {'source': url, 'location': location, 'target': target}
            if len(candidates) != 1:
                edge['status'] = 'UNRESOLVED'
            else:
                resolved = candidates[0]
                dest = output / sources[resolved]['target']
                aliases = [urljoin(url, normalized), urljoin(destination.as_uri(), normalized)]
                for alias in aliases:
                    if alias in mapping and mapping[alias] != dest:
                        raise ValueError('Conflicting catalog alias')
                    mapping[alias] = dest
                edge.update(status='RESOLVED_EXACT' if resolved == target and '\\' not in location else 'RESOLVED_EXPLICIT_ALIAS', resolved=resolved)
            edges.append(edge)
    # Validate everything before writing. No acquisition, compilation or source patching occurs.
    output.mkdir(mode=0o700, parents=False)
    try:
        for item in sources.values():
            dest = output / item['target']
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            dest.write_bytes(item['data']); dest.chmod(0o600)
        ET.register_namespace('', CATALOG_NS)
        catalog = ET.Element('{' + CATALOG_NS + '}catalog')
        for name, dest in sorted(mapping.items()):
            ET.SubElement(catalog, '{' + CATALOG_NS + '}uri', name=name, uri=dest.as_uri())
            ET.SubElement(catalog, '{' + CATALOG_NS + '}system', systemId=name, uri=dest.as_uri())
        ET.ElementTree(catalog).write(output / 'catalog.xml', encoding='utf-8', xml_declaration=True)
        report = {'kind': 'EXPERIMENTAL_OFFLINE_CATALOG_NOT_QUALIFICATION',
                  'artifactCount': len(sources), 'catalogEntries': 2 * len(mapping), 'edges': edges,
                  'artifacts': [{'url': u, 'sha256': v['sha256'], 'relativePath': v['target']} for u, v in sorted(sources.items())],
                  'unresolvedCount': sum(e['status'] == 'UNRESOLVED' for e in edges),
                  'schemaCompilationExecuted': False, 'schemaClosureApproved': False,
                  'sourceBytesModified': False, 'redistributionAuthorized': False, 'domainAdmission': False}
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        (output / 'catalog.xml').chmod(0o600); (output / 'report.json').chmod(0o600)
        return report
    except Exception:
        # Preserve partial output for inspection; never remove evidence implicitly.
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact-map', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = build(json.loads(args.artifact_map.read_text()), args.output)
    print(json.dumps({'artifactCount': result['artifactCount'], 'unresolvedCount': result['unresolvedCount'], 'schemaClosureApproved': False}))
    raise SystemExit(2 if result['unresolvedCount'] else 0)
