#!/usr/bin/env python3
"""Reproduce private offline xmllint diagnostics; not validator qualification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from build_oasis_catalog import build
from inventory_oasis_wire import inventory, ROOT


def diagnose(catalog_root, catalog_report, output):
    source = Path(catalog_root).resolve()
    report = json.loads(Path(catalog_report).read_text())
    audit = json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text())
    # Verify all source bytes and the exact official archive artifact set first.
    inspection = inventory(source, report, audit)
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('New private output directory outside domain required')
    output.mkdir(mode=0o700)
    entries = [{'url': row['url'], 'path': str(source/row['relativePath']), 'sha256': row['sha256']}
               for row in report['artifacts']]
    catalog = output/'catalog'
    rebuilt = build(entries, catalog)
    (output/'probe.xml').write_text('<validation/>')
    results = []
    env = {'PATH': os.environ['PATH'], 'XML_CATALOG_FILES': str(catalog/'catalog.xml')}
    for artifact in inspection['artifacts']:
        rel = artifact['path']
        if not rel.startswith('docs.oasis-open.org/energyinterop/ei/v1.0/os/xsd/'):
            continue
        command = ['/usr/bin/xmllint', '--nonet', '--noout', '--schema', str(catalog/rel), str(output/'probe.xml')]
        run = subprocess.run(command, capture_output=True, env=env, timeout=45)
        stem = Path(rel).stem
        (output/(stem+'-stdout.log')).write_bytes(run.stdout)
        (output/(stem+'-stderr.log')).write_bytes(run.stderr)
        results.append({'schema': rel, 'sourceSHA256': artifact['sha256'], 'exit': run.returncode,
                        'command': command, 'stderrSHA256': hashlib.sha256(run.stderr).hexdigest(),
                        'schemaCompilationPassed': run.returncode in (0, 3),
                        'probeIsNotConformanceFixture': True})
    version = subprocess.run(['/usr/bin/xmllint', '--version'], capture_output=True, timeout=5)
    result = {'kind': 'ACTUAL_OFFLINE_DIAGNOSTICS_NOT_VALIDATOR_QUALIFICATION',
              'catalogUnresolvedCount': rebuilt['unresolvedCount'],
              'catalogSHA256': hashlib.sha256((catalog/'catalog.xml').read_bytes()).hexdigest(),
              'validatorVersion': version.stderr.decode(), 'results': results,
              'networkDisabled': True, 'upstreamBytesModified': False, 'validatorQualified': False,
              'sourceClosureApproved': False, 'domainAdmission': False}
    (output/'report.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog-root', required=True, type=Path)
    parser.add_argument('--catalog-report', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = diagnose(args.catalog_root, args.catalog_report, args.output)
    print(json.dumps({'result': 'DIAGNOSTICS_ONLY', 'exits': [r['exit'] for r in result['results']],
                      'unresolved': result['catalogUnresolvedCount'], 'validatorQualified': False}))
    raise SystemExit(2 if result['catalogUnresolvedCount'] or any(not r['schemaCompilationPassed'] for r in result['results']) else 0)
