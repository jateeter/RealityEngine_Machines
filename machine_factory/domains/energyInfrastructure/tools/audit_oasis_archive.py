#!/usr/bin/env python3
"""Inventory official EI XML artifacts without extracting or redistributing them."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit
import zipfile
import xml.etree.ElementTree as ET

OFFICIAL_SHA256 = 'b1d4e83248e62d1c6fde8b883b63db57bf8962388778d562afd38cbbcb425242'
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_XML = 2 * 1024 * 1024


def audit(path, expected=OFFICIAL_SHA256):
    path = Path(path)
    if path.stat().st_size > MAX_ARCHIVE:
        raise ValueError('Archive size limit exceeded')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError('Archive digest differs from pinned source')
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if len(names) > 1000 or len(names) != len(set(names)):
            raise ValueError('Duplicate members or archive entry limit exceeded')
        for info in infos:
            name = info.filename
            if '\\' in name or name.startswith('/') or '..' in PurePosixPath(name).parts:
                raise ValueError('Unsafe archive member path')
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Symbolic link member refused')
        selected = sorted(n for n in names if n.endswith(('.xsd', '.wsdl')))
        rows = []
        for name in selected:
            info = archive.getinfo(name)
            if info.file_size > MAX_XML:
                raise ValueError('XML size limit exceeded')
            data = archive.read(name)
            # UTF-8 only: rejection happens before parsing, including UTF-16 declarations.
            source = data.decode('utf-8-sig')
            if re.search(r'<!\s*(DOCTYPE|ENTITY)\b', source, re.I):
                raise ValueError('DTD and entity declarations refused')
            root = ET.fromstring(source)
            imports = []
            for element in root.iter():
                tag = element.tag.rsplit('}', 1)[-1]
                if tag not in ('import', 'include', 'redefine'):
                    continue
                location = element.get('schemaLocation') or element.get('location')
                if not location:
                    continue
                parsed = urlsplit(location)
                item = {'location': location, 'namespace': element.get('namespace')}
                if parsed.scheme or parsed.netloc:
                    item['status'] = 'EXTERNAL_NOT_ACQUIRED'
                else:
                    normalized = location.replace('\\', '/')
                    parts = list(PurePosixPath(name).parent.parts)
                    for part in normalized.split('/'):
                        if part == '..':
                            if not parts:
                                raise ValueError('Import escapes archive root')
                            parts.pop()
                        elif part not in ('', '.'):
                            parts.append(part)
                    target = '/'.join(parts)
                    matches = [n for n in selected if n.casefold() == target.casefold()]
                    if target in selected:
                        item.update(status='EXACT_INTERNAL', resolved=target)
                    elif len(matches) == 1:
                        item.update(status='CASE_ALIAS_REQUIRED', resolved=matches[0])
                    else:
                        item['status'] = 'UNRESOLVED_INTERNAL'
                    item['backslashAliasRequired'] = '\\' in location
                imports.append(item)
            operations = [e.get('name') for e in root if e.tag.endswith('}interface') for e in e if e.tag.endswith('}operation')]
            rows.append({'path': name, 'sha256': hashlib.sha256(data).hexdigest(),
                         'targetNamespace': root.get('targetNamespace'), 'rootTag': root.tag,
                         'imports': imports, 'interfaceOperations': operations,
                         'operationPatterns': sorted({e.get('pattern') for e in root.iter() if e.get('pattern')})})
    external = sorted({i['location'] for r in rows for i in r['imports'] if i['status'] == 'EXTERNAL_NOT_ACQUIRED'})
    return {'kind': 'OASIS_EI_ARCHIVE_AUDIT_NOT_CONFORMANCE', 'archiveSHA256': digest,
            'artifactCount': len(rows), 'artifacts': rows, 'externalLocations': external,
            'schemaClosureComplete': False, 'schemaCompilationExecuted': False,
            'upstreamBytesModified': False, 'redistributionAuthorized': False,
            'domainAdmission': False, 'controlAction': 'DENY'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive), indent=2))
