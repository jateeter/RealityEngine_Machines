"""Verify current CTS tested bytes and explicitly superseded historical evidence."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

PREFIX = 'machine_factory/domains/energyInfrastructure/'
REQUIRED_CURRENT_INPUTS = {
    'assets/cts-specialist-contract-v004.1.json', 'assets/cts-integration-profile-v004.1.json',
    'assets/cts-payload-schema-pins-v004.1.json', 'schemas/cts-v004.1-payloads.schema.json',
    'acceptance/tn2387-v004/cts-source-resolutions-v004.1.json', 'examples/cts-v004.1-payload-fixtures.json',
    'agent-candidates/cts-specialist/services.owl', 'tools/build_cts_payload_schemas.py',
    'tools/validate_cts_payload.mjs', 'tools/test_cts_payload.mjs', 'tools/verify_cts_specialist_contract.py',
    'tools/verify_cts_payload_evidence.py', 'tools/test_tn2387_cts_evidence.py',
}
CLAIMS = {'peerAgreementVerified', 'liveCTSInteropQualified', 'nativeExecutionPerformed',
          'independentCertification', 'domainAdmission', 'authorizationGranted'}


def safe_relative(path):
    return (isinstance(path, str) and path and '\\' not in path and
            not PurePosixPath(path).is_absolute() and
            PurePosixPath(path).as_posix() == path and
            not any(p in ('..', '.git') for p in PurePosixPath(path).parts))


def current_input_errors(root, receipt):
    errors, seen = [], set()
    if receipt.get('kind') != 'LOCAL_SYNTHETIC_CTS_PAYLOAD_SCHEMA_QUALIFICATION_NOT_CONFORMANCE':
        errors.append('Wrong CTS qualification evidence kind')
    claims = receipt.get('claims', {})
    if (receipt.get('targetRelease') != 'V0.0.4' or set(claims) != CLAIMS or
            any(value is not False for value in claims.values())):
        errors.append('CTS qualification evidence promotes scope or authority')
    inputs = receipt.get('sourceInputs')
    if not isinstance(inputs, list) or not inputs:
        return errors + ['CTS qualification source inputs missing']
    root = Path(root).resolve()
    for entry in inputs:
        path, expected = entry.get('path'), entry.get('sha256')
        if not safe_relative(path) or path in seen:
            errors.append('Unsafe or duplicate CTS tested-source path'); continue
        seen.add(path)
        parts = PurePosixPath(path).parts
        actual = root / path
        if (not actual.is_file() or not actual.resolve().is_relative_to(root) or
                any((root / Path(*parts[:i])).is_symlink() for i in range(1, len(parts) + 1))):
            errors.append('Missing or linked CTS tested source: ' + path); continue
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            errors.append('Invalid CTS tested-source digest'); continue
        if hashlib.sha256(actual.read_bytes()).hexdigest() != expected:
            errors.append('CURRENT_CTS_QUALIFICATION_SOURCE_CHANGED: ' + path)
    return errors


def recorded_input_errors(root, receipt):
    errors = []
    commit = receipt.get('sourceCommit')
    if not isinstance(commit, str) or not re.fullmatch('[0-9a-f]{40}', commit):
        return ['CTS qualification requires an immutable source commit']
    repo = Path(subprocess.check_output(['git', '-c', 'core.fsmonitor=false', '-C', str(root),
                                       'rev-parse', '--show-toplevel'], text=True).strip())
    subprocess.run(['git', '-c', 'core.fsmonitor=false', 'merge-base', '--is-ancestor', commit, 'HEAD'],
                   cwd=repo, check=True, capture_output=True)
    for entry in receipt['sourceInputs']:
        if not safe_relative(entry['path']):
            errors.append('Unsafe recorded CTS source path'); continue
        raw = subprocess.check_output(['git', '-c', 'core.fsmonitor=false', 'show',
                                       commit + ':' + PREFIX + entry['path']], cwd=repo)
        if hashlib.sha256(raw).hexdigest() != entry['sha256']:
            errors.append('Recorded CTS source differs: ' + entry['path'])
    return errors


def check(root):
    root, errors = Path(root), []
    try:
        index = json.loads((root / 'acceptance/tn2387-v004/cts-qualification-index.json').read_text())
        if index['targetRelease'] != 'V0.0.4' or any(index['claims'].values()):
            errors.append('CTS qualification index promotes authority')
        entries = [(index['current'], True)] + [(r, False) for r in index['historical']]
        for entry, current in entries:
            if not safe_relative(entry['path']):
                errors.append('Unsafe CTS qualification receipt path'); continue
            raw = (root / entry['path']).read_bytes()
            if hashlib.sha256(raw).hexdigest() != entry['sha256']:
                errors.append('CTS qualification receipt changed: ' + entry['path']); continue
            receipt = json.loads(raw)
            errors.extend(recorded_input_errors(root, receipt))
            if current:
                if {r['path'] for r in receipt['sourceInputs']} != REQUIRED_CURRENT_INPUTS:
                    errors.append('Current CTS qualification must cover the complete validator/schema/test input set')
                errors.extend(current_input_errors(root, receipt))
            else:
                if entry['classification'] != 'HISTORICAL_SUPERSEDED_BY_PR613_REVIEW_CORRECTIONS_NOT_CURRENT_CODE_QUALIFICATION':
                    errors.append('Historical CTS evidence is not clearly superseded')
                if entry['sourceCommit'] != receipt['sourceCommit']:
                    errors.append('Historical CTS commit binding changed')
                by_path = {r['path']: r['sha256'] for r in receipt['sourceInputs']}
                repo = Path(subprocess.check_output(['git', '-c', 'core.fsmonitor=false', '-C', str(root),
                                                     'rev-parse', '--show-toplevel'], text=True).strip())
                receipt_commit = entry['receiptCommit']
                if not re.fullmatch('[0-9a-f]{40}', receipt_commit):
                    errors.append('Invalid historical receipt commit'); continue
                subprocess.run(['git', '-c', 'core.fsmonitor=false', 'merge-base', '--is-ancestor', receipt_commit, 'HEAD'],
                               cwd=repo, check=True, capture_output=True)
                original = subprocess.check_output(['git', '-c', 'core.fsmonitor=false', 'show',
                                                     receipt_commit + ':' + PREFIX + entry['path']], cwd=repo)
                if original != raw:
                    errors.append('Historical CTS receipt differs from its original committed bytes')
                if (set(receipt['claims']) != CLAIMS or any(value is not False for value in receipt['claims'].values())):
                    errors.append('Historical CTS receipt promotes authority')
                for alias in entry['sourceAliases']:
                    if not safe_relative(alias['preservedAlias']) or not alias['preservedAlias'].endswith('.txt'):
                        errors.append('Historical CTS source alias must be non-executable data'); continue
                    data = (repo / alias['preservedAlias']).read_bytes()
                    if hashlib.sha256(data).hexdigest() != alias['sha256'] or alias['sha256'] != by_path[alias['sourcePath']]:
                        errors.append('Historical CTS source alias changed')
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        errors.append(str(error))
    return errors
