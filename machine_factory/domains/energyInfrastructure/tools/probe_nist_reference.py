#!/usr/bin/env python3
"""Read-only NIST source and host-tool preflight; never builds or starts federates."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def probe(source):
    profile = json.loads((ROOT / 'assets/nist-reference-build.json').read_text())
    failures = []
    source = source.resolve()
    result = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    if result.returncode or result.stdout.strip() != profile['reference']['commit']:
        failures.append('REFERENCE_COMMIT_MISMATCH_OR_UNAVAILABLE')
    for entry in profile['reference']['files']:
        path = source / entry['path']
        if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            failures.append('REFERENCE_FILE_MISMATCH:' + entry['path'])
    dirty = subprocess.run(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all'], capture_output=True, text=True)
    if dirty.returncode or dirty.stdout.strip():
        failures.append('REFERENCE_CHECKOUT_DIRTY_OR_UNAVAILABLE')
    tools = {}
    for name in ['mvn', 'java', 'gridlabd']:
        path = shutil.which(name)
        # macOS system java can be a launcher that prompts for an installation.
        tools[name] = 'MACOS_LAUNCHER_NOT_QUALIFIED' if path == '/usr/bin/java' else ('PRESENT_VERSION_UNQUALIFIED' if path else 'MISSING')
        if tools[name] != 'PRESENT_VERSION_UNQUALIFIED':
            failures.append('TOOL_NOT_QUALIFIED:' + name)
    return dict(result='BLOCKED' if failures else 'SOURCE_PREFLIGHT_ONLY', blockers=failures,
                tools=tools, unverifiedDependencies=['Portico 2.1.0','UCEF core','UCEF GridLAB-D','UCEF gateway'],
                referenceCommit=profile['reference']['commit'], buildExecuted=False,
                securityQualified=False, acceptanceCasesRun=0, domainAdmitted=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.source)
    print(json.dumps(result, indent=2))
    raise SystemExit(2 if result['result'] == 'BLOCKED' else 0)
