"""End-to-end verified domain promotion: approved release -> frozen payload -> runtime copy."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factory_paths import factory_directory  # noqa: E402
import deployment  # noqa: E402


MACHINES_DERIVED_CHECKS = [
    ('corpus-index', ['python3', 'scripts/build-corpus-index.py', '--check'], ['python3', 'scripts/build-corpus-index.py', '--write']),
    ('semantic-bus-registry', ['python3', 'scripts/inventory-semantic-buses.py', '--check', '--summary-only'], ['python3', 'scripts/inventory-semantic-buses.py', '--write']),
    ('region-allocation', ['python3', 'scripts/build-region-allocation.py', '--check'], ['python3', 'scripts/build-region-allocation.py', '--write']),
    ('mutation-bus-allocation', ['python3', 'scripts/allocate-mutation-cells.py', '--check'], ['python3', 'scripts/allocate-mutation-cells.py', '--write']),
    ('arbitration-registry', ['python3', 'scripts/build-arbitration-registry.py', '--check'], ['python3', 'scripts/build-arbitration-registry.py', '--write']),
    ('lane-contracts', ['python3', 'scripts/backfill-lane-contracts.py', '--check'], ['python3', 'scripts/backfill-lane-contracts.py', '--write']),
    ('ces-contract-registry', ['python3', 'scripts/build-ces-contract-registry.py', '--check'], ['python3', 'scripts/build-ces-contract-registry.py', '--write']),
]


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _run_cmd(argv, cwd):
    return subprocess.run([str(x) for x in argv], cwd=str(cwd), capture_output=True, text=True)


def default_tag_checker(repo: Path, tag: str) -> str:
    res = _run_cmd(['git', 'ls-remote', '--tags', 'origin', f'refs/tags/{tag}^{{}}'], repo)
    deployment.require(res.returncode == 0, f'Failed to query remote tag {tag}: {res.stderr.strip()}')
    line = res.stdout.strip()
    deployment.require(bool(line), f'Published approval tag not found on origin: {tag}')
    return line.split()[0]


def default_approval_fetcher(repo: Path, origin_slug: str, tag: str) -> bytes:
    with tempfile.TemporaryDirectory() as td:
        res = _run_cmd(
            ['gh', 'release', 'download', tag, '--repo', origin_slug, '--pattern', 'approval.json', '--dir', td],
            repo,
        )
        deployment.require(
            res.returncode == 0,
            f'Failed to download approval.json from release {tag}: {(res.stderr or res.stdout).strip()}',
        )
        downloaded = Path(td) / 'approval.json'
        deployment.require(downloaded.is_file(), f'Release {tag} did not provide approval.json')
        return downloaded.read_bytes()


def check_downstream_artifacts(repo: Path, *, run_checks: bool = True) -> dict:
    """Inspect downstream full-corpus artifacts without modifying any files."""
    if not run_checks:
        return {
            'machinesDerived': {'status': 'UNCHECKED', 'stale': []},
            'oracles': {'status': 'UNCHECKED'},
            'engineCesgen': {'status': 'UNCHECKED'},
            'openclawIndex': {'status': 'UNCHECKED'},
            'cesShards': {'status': 'UNCHECKED'},
        }

    stale_derived = []
    for name, check_cmd, _ in MACHINES_DERIVED_CHECKS:
        script_path = repo / check_cmd[1]
        if not script_path.is_file():
            continue
        res = _run_cmd(check_cmd, repo)
        if res.returncode != 0:
            stale_derived.append(name)
    machines_derived = {'status': 'STALE' if stale_derived else 'CURRENT', 'stale': stale_derived}

    ci_dir = repo.parent / 'RealityEngine_CI'
    cpp_dir = repo.parent / 'RealityEngine_CPP'
    scala_dir = repo.parent / 'RealityEngine_Scala'
    openclaw_dir = repo.parent / 'localOpenClawStack'

    if (ci_dir / 'scripts/cesgen-oracles.mjs').is_file() and shutil.which('node'):
        res = _run_cmd(['node', 'scripts/cesgen-oracles.mjs', '--check'], ci_dir)
        oracles = {'status': 'CURRENT' if res.returncode == 0 else 'STALE'}
    else:
        oracles = {'status': 'UNCHECKED', 'reason': 'RealityEngine_CI or node not available'}

    if (ci_dir / 'scripts/cesgen.mjs').is_file() and cpp_dir.is_dir() and scala_dir.is_dir() and shutil.which('node'):
        res = _run_cmd(['node', 'scripts/cesgen.mjs', '--all', '--check'], ci_dir)
        engine_cesgen = {'status': 'CURRENT' if res.returncode == 0 else 'STALE'}
    else:
        engine_cesgen = {'status': 'UNCHECKED', 'reason': 'Sibling CI/CPP/Scala checkouts or node not available'}

    if (ci_dir / 'scripts/check-corpus-exit-criteria.py').is_file() and openclaw_dir.is_dir():
        res = _run_cmd(
            ['python3', 'scripts/check-corpus-exit-criteria.py', '--machines', str(repo), '--openclaw', str(openclaw_dir), '--require-current-digest'],
            ci_dir,
        )
        openclaw = {'status': 'CURRENT' if res.returncode == 0 else 'STALE'}
    else:
        openclaw = {'status': 'UNCHECKED', 'reason': 'Sibling CI/localOpenClawStack not available'}

    ces_reg_path = repo / 'domains/ces-contract-registry.json'
    if ces_reg_path.is_file():
        ces_reg = deployment.read(ces_reg_path)
        scopes = ces_reg.get('scopes', {})
        unrecorded = sorted(k for k, v in scopes.items() if v.get('status') != 'recorded')
        ces_shards = {
            'status': 'STALE' if (unrecorded or 'ces-contract-registry' in stale_derived) else 'CURRENT',
            'scopeCount': len(scopes),
            'unrecordedScopes': unrecorded,
        }
    else:
        ces_shards = {'status': 'UNCHECKED'}

    return {
        'machinesDerived': machines_derived,
        'oracles': oracles,
        'engineCesgen': engine_cesgen,
        'openclawIndex': openclaw,
        'cesShards': ces_shards,
    }


def rebuild_downstream_artifacts(repo: Path, status_before: dict, *, force_full_corpus: bool = False) -> dict:
    """Rebuild stale deterministic downstream artifacts in full-corpus context."""
    rebuilt = []
    manual_required = []

    need_derived = force_full_corpus or status_before.get('machinesDerived', {}).get('status') == 'STALE'
    if need_derived:
        for name, _, write_cmd in MACHINES_DERIVED_CHECKS:
            if not (repo / write_cmd[1]).is_file():
                continue
            res = _run_cmd(write_cmd, repo)
            deployment.require(res.returncode == 0, f'Downstream rebuild failed ({name}): {(res.stderr or res.stdout).strip()}')
            rebuilt.append(name)
        # Re-run region allocation after semantic bus inventory if both exist.
        if (repo / 'scripts/build-region-allocation.py').is_file():
            res = _run_cmd(['python3', 'scripts/build-region-allocation.py', '--write'], repo)
            deployment.require(res.returncode == 0, f'Downstream rebuild failed (region-allocation): {(res.stderr or res.stdout).strip()}')

    ci_dir = repo.parent / 'RealityEngine_CI'
    cpp_dir = repo.parent / 'RealityEngine_CPP'
    scala_dir = repo.parent / 'RealityEngine_Scala'
    openclaw_dir = repo.parent / 'localOpenClawStack'

    if (force_full_corpus or status_before.get('engineCesgen', {}).get('status') == 'STALE') and (ci_dir / 'scripts/cesgen.mjs').is_file() and cpp_dir.is_dir() and scala_dir.is_dir() and shutil.which('node'):
        res = _run_cmd(['node', 'scripts/cesgen.mjs', '--all'], ci_dir)
        deployment.require(res.returncode == 0, f'Downstream cesgen rebuild failed: {(res.stderr or res.stdout).strip()}')
        rebuilt.append('engineCesgen')

    if (force_full_corpus or status_before.get('oracles', {}).get('status') == 'STALE') and (ci_dir / 'scripts/cesgen-oracles.mjs').is_file() and shutil.which('node'):
        res = _run_cmd(['node', 'scripts/cesgen-oracles.mjs', '--write'], ci_dir)
        deployment.require(res.returncode == 0, f'Downstream oracles rebuild failed: {(res.stderr or res.stdout).strip()}')
        rebuilt.append('oracles')

    if (force_full_corpus or status_before.get('openclawIndex', {}).get('status') == 'STALE') and (openclaw_dir / 'scripts/sync-machine-agents.sh').is_file():
        res = _run_cmd(['bash', 'scripts/sync-machine-agents.sh'], openclaw_dir)
        deployment.require(res.returncode == 0, f'Downstream OpenClaw agent index rebuild failed: {(res.stderr or res.stdout).strip()}')
        rebuilt.append('openclawIndex')

    if status_before.get('cesShards', {}).get('status') == 'STALE' or force_full_corpus:
        ces_after = check_downstream_artifacts(repo, run_checks=True).get('cesShards', {})
        if ces_after.get('status') == 'STALE':
            manual_required.append('cesShards: live 5-of-5 CES recording required (cannot be fabricated offline)')

    return {'rebuilt': rebuilt, 'manualRequired': manual_required}


def promote(
    repo: Path,
    domain: str,
    version: str,
    *,
    deployment_version: str | None = None,
    source_dir: Path | None = None,
    write: bool = False,
    json_output: bool = False,
    origin_slug: str | None = None,
    tag_checker=None,
    approval_fetcher=None,
    production_verifier=None,
    downstream_checker=None,
    downstream_rebuilder=None,
    stream=None,
) -> dict:
    """Run the end-to-end verified promotion workflow (dry-run by default)."""
    repo = Path(repo).resolve()
    dv = deployment_version or version
    source = Path(source_dir).resolve() if source_dir else (repo / 'machines/domains' / domain)
    out_stream = stream if stream is not None else sys.stdout
    events = []
    current_step = 'preconditions'

    def emit(step: str, state: str, *, hashes: dict | None = None, stop: str | None = None, details: dict | None = None):
        event = {
            'schemaVersion': '1.0.0',
            'step': step,
            'state': state,
            'domain': domain,
            'version': version,
            'deploymentVersion': dv,
            'timestamp': _now(),
            'hashes': hashes or {},
            'stop': stop,
            'details': details or {},
        }
        events.append(event)
        if json_output:
            out_stream.write(json.dumps(event, sort_keys=True) + '\n')
            out_stream.flush()
        else:
            suffix = f' — {stop}' if stop else ''
            print(f'[{state}] {step} ({domain} {version} -> deployment {dv}){suffix}', file=out_stream, flush=True)
        return event

    try:
        # Step 1: preconditions (status accepted, approval tag exists, in-memory payload manifest)
        current_step = 'preconditions'
        deployment.identity(domain, version, 'PRODUCTION')
        deployment.identity(domain, dv, 'PRODUCTION')
        manifest_file = repo / 'domains/domain-manifest.json'
        deployment.require(manifest_file.is_file(), 'Missing domains/domain-manifest.json')
        domain_manifest = deployment.read(manifest_file)
        entry = domain_manifest.get('domains', {}).get(domain)
        deployment.require(entry is not None and entry.get('status') == 'accepted',
                           f'Domain must have status accepted in domains/domain-manifest.json: {domain}')
        tag = f'domain/{domain}/v{version}'
        tag_fn = tag_checker or default_tag_checker
        tag_commit = tag_fn(repo, tag)
        payload_path, payload_manifest = deployment.package(
            repo, domain, dv, 'PRODUCTION', source, write=False, domain_version=version
        )
        folder = factory_directory(repo, domain) / 'deployments' / dv
        if folder.exists() and not payload_path.exists():
            deployment.require(False, 'Unfinished payload directory exists; inspect it before reusing this version')
        emit(
            'preconditions',
            'PASS',
            hashes={'approvalTagCommit': tag_commit, 'payloadManifestInMemorySHA256': deployment.objecthash(payload_manifest)},
            details={'tag': tag, 'machineCount': len(payload_manifest['files']), 'source': str(source.relative_to(repo))},
        )

        # Step 2: download approval.json from published release
        current_step = 'download-approval'
        if approval_fetcher is not None:
            approval_bytes = approval_fetcher(repo, origin_slug or '', tag)
        else:
            deployment.require(bool(origin_slug), 'GitHub origin repository is required to fetch approval.json')
            approval_bytes = default_approval_fetcher(repo, origin_slug, tag)
        deployment.require(bool(approval_bytes), f'Empty approval.json downloaded from release {tag}')
        try:
            approval_obj = json.loads(approval_bytes.decode('utf-8'))
        except Exception as exc:
            raise ValueError(f'Downloaded approval.json is not valid JSON: {exc}') from exc
        deployment.require(
            approval_obj.get('state') == 'APPROVED_MERGED'
            and approval_obj.get('domain') == domain
            and approval_obj.get('version') == version,
            f'Release {tag} approval.json is not APPROVED_MERGED for {domain} {version}',
        )
        evidence_sha = _sha256_bytes(approval_bytes)
        evidence_path = folder / 'approval-evidence.json'
        if evidence_path.exists():
            deployment.inside(repo, evidence_path)
            deployment.require(
                evidence_path.read_bytes() == approval_bytes,
                'Existing approval-evidence.json differs from release approval.json; never overwrite',
            )
        emit(
            'download-approval',
            'PASS',
            hashes={'approvalEvidenceSHA256': evidence_sha},
            details={'tag': tag, 'mergeCommit': approval_obj.get('mergeCommit'), 'runId': approval_obj.get('runId')},
        )

        # Step 3: verify approval certification & deployment preconditions in memory (zero writes)
        current_step = 'verify-approval'
        deployment.verify_evidence(repo, payload_manifest, approval_obj, None, production_verifier)
        precheck = deployment.check_deploy_preconditions(repo, payload_manifest, approval_bytes)
        emit(
            'verify-approval',
            'PASS',
            hashes={'approvalEvidenceSHA256': evidence_sha, 'mergeCommit': approval_obj.get('mergeCommit', '')},
            details={
                'runtimeBytesChanged': precheck['runtimeBytesChanged'],
                'alreadyDeployed': precheck['alreadyDeployed'],
                'machineCount': len(payload_manifest['files']),
            },
        )

        # Step 4: inspect full-corpus downstream artifacts
        current_step = 'downstream-check'
        check_fn = downstream_checker or (lambda r: check_downstream_artifacts(r, run_checks=True))
        downstream_status = check_fn(repo)
        stale_items = [k for k, v in downstream_status.items() if isinstance(v, dict) and v.get('status') == 'STALE']
        emit(
            'downstream-check',
            'PASS',
            details={'artifacts': downstream_status, 'stale': stale_items, 'runtimeBytesChanged': precheck['runtimeBytesChanged']},
        )

        # Dry run stops before any filesystem mutation
        if not write:
            for step_name in ('freeze-payload', 'store-evidence', 'deploy', 'downstream-rebuild', 'check-deployment'):
                emit(step_name, 'DRY_RUN', details={'reason': 'Pass --write to execute deployment writes'})
            summary = {
                'mode': 'DRY_RUN',
                'domain': domain,
                'version': version,
                'deploymentVersion': dv,
                'machineCount': len(payload_manifest['files']),
                'runtimeBytesChanged': precheck['runtimeBytesChanged'],
                'staleDownstream': stale_items,
                'nextSteps': [
                    f'./scripts/approve-domain.sh promote --domain {domain} --version {version}'
                    + (f' --deployment-version {dv}' if dv != version else '')
                    + ' --write',
                    f'Commit {folder.relative_to(repo)} and domains/deployments/{domain}/{{{dv}.json,current.json}}, open PR, review and merge.',
                    f'./scripts/approve-domain.sh publish-deployment --domain {domain} --version {dv}',
                ],
            }
            emit('summary', 'DRY_RUN', hashes={'approvalEvidenceSHA256': evidence_sha}, details=summary)
            return {'state': 'DRY_RUN', 'events': events, 'summary': summary}

        # Write phase with strict DEPLOYMENT-ONLY rollback (never touches approval tags/releases/ledgers)
        existed_folder = folder.exists()
        existed_evidence = evidence_path.exists()
        target = repo / 'machines/domains' / domain
        receipts_dir = repo / 'domains/deployments' / domain
        record_path = receipts_dir / f'{dv}.json'
        current_path = receipts_dir / 'current.json'
        existed_record = record_path.exists()
        old_current_bytes = current_path.read_bytes() if current_path.exists() else None
        old_target_files = {
            name: (target / name).read_bytes() if (target / name).exists() else None
            for name in payload_manifest['files']
        }

        try:
            current_step = 'freeze-payload'
            frozen_manifest_path, frozen_manifest = deployment.package(
                repo, domain, dv, 'PRODUCTION', source, write=True, domain_version=version
            )
            emit(
                'freeze-payload',
                'PASS',
                hashes={'payloadManifestSHA256': deployment.filehash(frozen_manifest_path)},
                details={'payloadManifest': str(frozen_manifest_path.relative_to(repo)), 'machineCount': len(frozen_manifest['files'])},
            )

            current_step = 'store-evidence'
            if not evidence_path.exists():
                deployment.atomic_write(evidence_path, approval_bytes, exclusive=True)
            else:
                deployment.require(
                    evidence_path.read_bytes() == approval_bytes,
                    'Existing approval-evidence.json differs from release approval.json; never overwrite',
                )
            emit(
                'store-evidence',
                'PASS',
                hashes={'approvalEvidenceSHA256': deployment.filehash(evidence_path)},
                details={'approvalEvidence': str(evidence_path.relative_to(repo))},
            )

            current_step = 'deploy'
            record = deployment.deploy(
                repo, frozen_manifest_path, evidence_path, waiver_path=None, write=True, production_verifier=production_verifier
            )
            emit(
                'deploy',
                'PASS',
                hashes={
                    'payloadManifestSHA256': record['payloadManifestSHA256'],
                    'approvalEvidenceSHA256': record['approvalEvidenceSHA256'],
                    'receiptSHA256': deployment.filehash(record_path),
                },
                details={
                    'state': record['state'],
                    'target': record['target'],
                    'receipt': str(record_path.relative_to(repo)),
                    'machineCount': record['machineCount'],
                },
            )

            current_step = 'downstream-rebuild'
            if precheck['runtimeBytesChanged'] or stale_items:
                rebuild_fn = downstream_rebuilder or (
                    lambda r, st, force: rebuild_downstream_artifacts(r, st, force_full_corpus=force)
                )
                rebuild_result = rebuild_fn(repo, downstream_status, precheck['runtimeBytesChanged'])
                emit(
                    'downstream-rebuild',
                    'REBUILT' if rebuild_result.get('rebuilt') else 'PASS',
                    details=rebuild_result,
                )
            else:
                rebuild_result = {'rebuilt': [], 'manualRequired': []}
                emit(
                    'downstream-rebuild',
                    'PASS',
                    details={'rebuilt': [], 'manualRequired': [], 'confirmedZeroDrift': True},
                )

            current_step = 'check-deployment'
            verified = deployment.check_deployment(repo, domain, dv)
            emit(
                'check-deployment',
                'PASS',
                hashes={'receiptSHA256': deployment.filehash(record_path)},
                details={'state': 'VERIFIED', 'machineCount': verified['machineCount'], 'approvalContext': verified['approvalContext']},
            )
        except BaseException:
            # Deployment-only rollback: restore runtime target, deployment receipts,
            # and any newly created factory deployment directory. Never touches
            # approval tags, GitHub releases, or domains/approvals/ ledgers.
            for name, orig in old_target_files.items():
                p = target / name
                if orig is None:
                    p.unlink(missing_ok=True)
                else:
                    deployment.atomic_write(p, orig)
            if not existed_record:
                record_path.unlink(missing_ok=True)
            if old_current_bytes is None:
                current_path.unlink(missing_ok=True)
            else:
                deployment.atomic_write(current_path, old_current_bytes)
            if not existed_evidence:
                evidence_path.unlink(missing_ok=True)
            if not existed_folder and folder.exists():
                shutil.rmtree(folder, ignore_errors=True)
            raise

        summary = {
            'mode': 'WRITE',
            'state': 'VERIFIED',
            'domain': domain,
            'version': version,
            'deploymentVersion': dv,
            'machineCount': verified['machineCount'],
            'payloadManifest': str(frozen_manifest_path.relative_to(repo)),
            'approvalEvidence': str(evidence_path.relative_to(repo)),
            'receipt': str(record_path.relative_to(repo)),
            'currentPointer': str(current_path.relative_to(repo)),
            'rebuiltDownstream': rebuild_result.get('rebuilt', []),
            'manualRequired': rebuild_result.get('manualRequired', []),
            'nextSteps': [
                f'Review git status and open a deployment PR committing {folder.relative_to(repo)} and domains/deployments/{domain}/{{{dv}.json,current.json}}.',
                'Merge the reviewed deployment PR to main.',
                f'./scripts/approve-domain.sh publish-deployment --domain {domain} --version {dv}',
            ],
        }
        emit(
            'summary',
            'PASS',
            hashes={
                'payloadManifestSHA256': verified['payloadManifestSHA256'],
                'approvalEvidenceSHA256': verified['approvalEvidenceSHA256'],
                'receiptSHA256': deployment.filehash(record_path),
            },
            details=summary,
        )
        return {'state': 'VERIFIED', 'events': events, 'summary': summary}

    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        emit(
            current_step,
            'STOPPED',
            stop=str(exc),
            details={'rollbackScope': 'DEPLOYMENT_ONLY' if write else 'NONE'},
        )
        raise
