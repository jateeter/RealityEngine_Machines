"""Exact-build signed execution review, separate from case acceptance/certification."""
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid
import shutil
import sys
from ac01_review_overlay import ROOT, build_overlay, canonical, sha
from ac01_complete_native import PROFILE, voting_set
from pinned_package_fence import source_snapshot
from seal_assets import inventory
from specialist_certification import verify_envelope

SCOPE = 'PINNED_NOMINAL_FIVE_STEP_SIMULATION'


def digest(value):return sha(canonical(value))


def repository_pin(path, require_clean=True, prefixes=()):
    path = Path(path).resolve(strict=True)
    if require_clean and subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain'], text=True):
        raise ValueError('Clean isolated runtime checkout required: ' + path.name)
    names = subprocess.check_output(['git', '-C', str(path), 'ls-files', '-z', '--', *prefixes]).decode().split('\0')
    pins = {}
    for name in names:
        if not name:continue
        item = path/name
        if not item.resolve(strict=True).is_relative_to(path) or not item.is_file():
            raise ValueError('Tracked runtime input outside its source root')
        pins[name] = sha(item.read_bytes())
    return {'commit': subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip(),
            'trackedSourceManifestSHA256': digest(pins),
            'trackedSourceScope': list(prefixes) if prefixes else 'ALL_TRACKED_FILES'}


def node_dependencies(repo=ROOT.parents[2], domain=ROOT):
    repo=Path(repo);domain=Path(domain)
    lock=json.loads((repo/'package-lock.json').read_text())
    modules=(repo/'node_modules').resolve(strict=True)
    current=domain
    while current!=repo:
        candidate=current/'node_modules'
        if (candidate.exists() or candidate.is_symlink()) and candidate.resolve(strict=True)!=modules:
            raise ValueError('Ambiguous simulator/schema dependency resolution')
        current=current.parent
        if not current.is_relative_to(repo):raise ValueError('Domain must be within its package repository')
    pending=['ajv','ajv-formats'];pins={}
    while pending:
        name=pending.pop()
        if name in pins:continue
        expected=lock['packages']['node_modules/'+name]
        package=modules/name
        if not package.resolve(strict=True).is_relative_to(modules) or (package/'node_modules').exists():
            raise ValueError('Reviewed flat simulator dependency layout required')
        actual=json.loads((package/'package.json').read_text())
        if actual['version']!=expected['version']:raise ValueError('Simulator dependency differs from lock: '+name)
        files={str(p.relative_to(package)):sha(p.read_bytes()) for p in package.rglob('*') if p.is_file()}
        if any(p.is_symlink() for p in package.rglob('*')):
            raise ValueError('Unreviewed nested dependency link')
        pins[name]={'version':actual['version'],'lockIntegrity':expected.get('integrity'),
                    'filesSHA256':digest(files)}
        pending.extend(expected.get('dependencies',{}))
    return {'lockSHA256':sha((repo/'package-lock.json').read_bytes()),'packages':pins}


def runtime_inputs(args):
    names = voting_set(args.ci_root)
    repos = {}
    for name in names:
        path = getattr(args, name + '_root')
        repos[name] = repository_pin(path)
    tools = {}
    for name in ('scala_compiler', 'scala_library', 'scala_reflect', 'scala_dependencies',
                 'scala_pe_uuid', 'quicklisp', 'go_bin', 'cargo_bin'):
        path = Path(getattr(args, name)).resolve(strict=True)
        tools[name] = sha(path.read_bytes())
    for name in ('node', 'java', 'sbcl', 'c++'):
        selected = shutil.which(name)
        if selected is None:raise ValueError('Pinned execution tool unavailable: ' + name)
        tools[name] = sha(Path(selected).resolve(strict=True).read_bytes())
    tools['python'] = sha(Path(sys.executable).resolve(strict=True).read_bytes())
    tools['rustc'] = sha((Path(args.cargo_bin).resolve().parent/'rustc').read_bytes())
    tools['openssl'] = sha(Path(args.openssl).resolve(strict=True).read_bytes())
    return {'voters': list(names), 'repositories': repos, 'toolFilesSHA256': tools,
            'simulatorDependencies':node_dependencies(),
            'integrationSources': {'ci': repository_pin(args.ci_root, False, ('scripts', 'config', 'certs')),
                                   'localai': repository_pin(args.localai_root, False)},
            'votingSetSHA256': sha((args.ci_root / 'scripts/lib/voting_set.py').read_bytes()),
            'quorumContractSHA256': sha((args.ci_root / 'docs/QUORUM_CONTRACT.md').read_bytes()),
            'transportProfileSHA256': sha((args.ci_root / 'config/transport-profile.json').read_bytes()),
            'pkiImplementationSHA256': sha((args.ci_root / 'scripts/lib/re_pki.py').read_bytes()),
            'tlsImplementationSHA256': sha((args.localai_root / 'services/api/core/lane_tls.py').read_bytes())}


def execution_contract(args=None):
    if inventory(ROOT) != json.loads((ROOT / 'asset-manifest.json').read_text()):
        raise ValueError('Seal and review the exact complete-runner package first')
    overlay = build_overlay()
    contract = {'kind': 'AC01_COMPLETE_EXECUTION_CONTRACT', 'scope': SCOPE, 'profile': PROFILE,
                'overlaySHA256': overlay['overlaySHA256'],
                'packageSHA256': digest(source_snapshot()),
                'scenarioSHA256': overlay['scenarioSHA256'],
                'criteria': [r['id'] for r in overlay['criteria']],
                'conditionsSHA256': digest(overlay['conditions']),
                'runtimeInputs': None if args is None else runtime_inputs(args),
                'executionId': None if args is None else str(uuid.UUID(args.execution_id)),
                'privateWorkBindingSHA256': None if args is None else digest(str(args.work_dir.resolve())),
                'automaticRetryAllowed': False, 'baselineMutationAllowed': False,
                'physicalEquipmentQualified': False, 'deployedQuorumQualified': False}
    return contract, overlay


def verify_execution_review(contract, overlay, envelope, policy, *, openssl, now_ms=None, rehearsal=False):
    at = int(time.time()*1000) if now_ms is None else now_ms
    if type(at) is not int or at < 0 or type(rehearsal) is not bool:
        raise ValueError('Explicit trusted time/mode required')
    if policy.get('kind') != 'TRUSTED_AC01_COMPLETE_REVIEW_POLICY':
        raise ValueError('Explicit operator-bound review policy required')
    body = envelope.get('payload', {})
    fields = {'kind', 'decisionId', 'decision', 'scope', 'reviewerPrincipal', 'reviewClass',
              'contractSHA256', 'overlaySHA256', 'conditionsSHA256', 'parentReviews',
              'competenceStatement', 'conflictStatement', 'rationale', 'issuedAtMs',
              'expiresAtMs', 'qualificationFixture'}
    if not isinstance(body, dict) or set(body) != fields or body['kind'] != 'AC01_NOMINAL_EXECUTION_REVIEW_DECISION':
        raise ValueError('Exact signed execution-review schema required')
    if (body['scope'] != SCOPE or body['decision'] != 'AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION'
            or body['contractSHA256'] != digest(contract)
            or body['overlaySHA256'] != overlay['overlaySHA256']
            or body['conditionsSHA256'] != digest(overlay['conditions'])
            or contract['overlaySHA256'] != overlay['overlaySHA256']
            or contract['runtimeInputs'] is None):
        raise ValueError('Exact package/runtime/review/condition contract required')
    if str(uuid.UUID(body['decisionId'])) != body['decisionId']:
        raise ValueError('Unique canonical decision identity required')
    reviewer = policy.get('reviewers', {}).get(body['reviewerPrincipal'])
    if (not reviewer or reviewer.get('enabled') is not True
            or reviewer.get('reviewClass') != body['reviewClass']
            or reviewer.get('mayAuthorizeNominalSimulation') is not True
            or body['reviewClass'] not in ('AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT', 'INDEPENDENT_ENGINEERING_REVIEW')):
        raise ValueError('Reviewer not enrolled for this execution scope/class')
    if type(body['qualificationFixture']) is not bool or body['qualificationFixture'] != rehearsal:
        raise ValueError('Fixture approval cannot authorize a real complete-case result')
    if rehearsal and reviewer.get('allowQualificationFixture') is not True:
        raise ValueError('Reviewer is not approved for fixture rehearsals')
    if type(reviewer.get('qualificationOnly')) is not bool or (not rehearsal and reviewer['qualificationOnly']):
        raise ValueError('Qualification-only reviewer cannot authorize actual complete-case execution')
    key = Path(reviewer['publicKeyFile']).resolve(strict=True)
    if sha(key.read_bytes()) != reviewer['publicKeyFileSHA256']:
        raise ValueError('Operator-pinned review key changed')
    verify_envelope(envelope, key, openssl)
    maximum = policy.get('maxApprovalLifetimeMs', 3600000)
    if (type(maximum) is not int or not 1 <= maximum <= 86400000
            or any(type(body[k]) is not int for k in ('issuedAtMs', 'expiresAtMs'))
            or not body['issuedAtMs'] <= at < body['expiresAtMs']
            or not 0 < body['expiresAtMs'] - body['issuedAtMs'] <= maximum):
        raise ValueError('Fresh bounded execution review required')
    expected = {name: 'ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS'
                for name in overlay['pendingParentReviews']}
    if body['parentReviews'] != expected or len(expected) != 7:
        raise ValueError('All seven pending parent reviews require explicit scoped execution decisions')
    for name in ('competenceStatement', 'conflictStatement', 'rationale'):
        if not isinstance(body[name], str) or not body[name].strip() or len(body[name]) > 4000:
            raise ValueError('Explicit reviewer competence/conflict/rationale required')
    return {'decisionSHA256': digest(envelope), 'policySHA256': digest(policy),
            'contractSHA256': digest(contract), 'overlaySHA256': overlay['overlaySHA256'],
            'reviewerPrincipal': body['reviewerPrincipal'], 'reviewClass': body['reviewClass'],
            'expiresAtMs': body['expiresAtMs'], 'qualificationFixture': rehearsal,
            'parentDecisionsScope': 'EXECUTION_ONLY_NOT_CASE_ACCEPTANCE',
            'independentCertification': False, 'domainAdmission': False}
