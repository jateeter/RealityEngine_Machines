#!/usr/bin/env python3
"""Prepare reproducible source/layout pins offline; no runtime or credential access."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
PREFIX = 'machine_factory/domains/energyInfrastructure/'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def artifact(root, path):
    path = Path(path)
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Unsafe or missing input: ' + str(path))
    rel = path.relative_to(root).as_posix()
    # Reject symlinked parents even when their targets happen to be in root.
    if any((root / Path(*Path(rel).parts[:i])).is_symlink() for i in range(1, len(Path(rel).parts) + 1)):
        raise ValueError('Linked input parent: ' + rel)
    raw = path.read_bytes()
    return {'path': rel, 'sha256': sha(raw), 'bytes': len(raw)}


def corpus_cohort(root, folder):
    paths = sorted((root / folder).rglob('*.json'))
    if not paths:
        raise ValueError('Empty corpus cohort: ' + folder)
    files, layout, names = [], [], []
    for path in paths:
        files.append(artifact(root, path))
        machine = json.loads(path.read_text())['machine']
        names.append(machine['name'])
        mapping = machine['perceptualMapping']
        regions = {}
        for side in ('input', 'output'):
            region = mapping[side]
            start, length = region['offset'], region['length']
            if type(start) is not int or start < 0 or type(length) is not int or length <= 0:
                raise ValueError('Invalid machine region: ' + str(path))
            regions[side] = {'offset': start, 'length': length}
        layout.append({'path': path.relative_to(root).as_posix(), 'name': machine['name'], 'regions': regions})
    return {'folder': folder, 'machineCount': len(files), 'files': files,
            'corpusHash': sha(canonical(files)), 'layoutRecords': layout,
            'addressLayoutHash': sha(canonical(layout)),
            'requiredDeclaredRegionSpan': max(r['offset'] + r['length']
                                               for m in layout for r in m['regions'].values()),
            'names': names,
            'scope': 'DECLARED_INPUT_OUTPUT_REGIONS_ONLY_NOT_BUS_CLONE_OR_PE_SIZING_PROOF'}


def prepare(root, as_of):
    root = root.resolve()
    cohorts = [corpus_cohort(root, folder) for folder in (
        'machines/domains', PREFIX + 'machines', PREFIX + 'candidate-machines')]
    pinned = [PREFIX + x for x in (
        'assets/cts-integration-profile-v004.json', 'assets/tn2387-runtime-profile-v004.json',
        'assets/iso4217-currency-context.json', 'assets/iso3166-country-context.json',
        'acceptance/tn2387-v004/cts-operation-type-crosswalk.json',
        'acceptance/tn2387-v004/cts-uml-type-review.json',
        'tools/build_tn2387_crosswalk.py', 'tools/prepare_tn2387_baseline.py',
        'tools/tn2387_runtime_preflight.py', 'tools/test_tn2387_runtime_preflight.py')]
    pinned += ['domains/domain-manifest.json', 'domains/region-allocation.json']
    artifacts = [artifact(root, root / name) for name in pinned]
    artifacts += [f for c in cohorts for f in c['files']]
    artifacts.sort(key=lambda f: f['path'])
    if len({f['path'] for f in artifacts}) != len(artifacts):
        raise ValueError('Duplicate artifact paths')
    by_path = {r['path']: r['sha256'] for r in artifacts}
    canonical_names = set(cohorts[0]['names'])
    overlaps = sorted(canonical_names & set(cohorts[1]['names']))
    commit = subprocess.check_output(['git', '-c', 'core.fsmonitor=false', '-C', str(root),
                                      'rev-parse', 'HEAD'], text=True).strip()
    return {
        'schemaVersion': 1, 'targetRelease': 'V0.0.4', 'preparedAt': as_of,
        'status': 'OFFLINE_INPUTS_PINNED_LIVE_BASELINE_NOT_READY',
        'freePorts': True, 'sourceCommits': {'RealityEngine_Machines': commit},
        'sourcePinInterpretation': 'Commit is lineage; artifact hashes identify exact candidate bytes. No runtime build identity asserted.',
        'artifacts': artifacts, 'inputInventorySHA256': sha(canonical(artifacts)),
        'corpusHash': cohorts[0]['corpusHash'], 'addressLayoutHash': cohorts[0]['addressLayoutHash'],
        'corpusHashScope': 'Canonical corpus candidate only, not selected CTS runtime payload',
        'cohorts': cohorts,
        'coLoadNameCollisions': overlaps, 'coLoadingApproved': False,
        'configurationHash': by_path[PREFIX + 'assets/tn2387-runtime-profile-v004.json'],
        'configurationApplied': False,
        'testHarnessHash': by_path[PREFIX + 'tools/tn2387_runtime_preflight.py'],
        'testHarnessScope': 'READ_ONLY_PREFLIGHT_NOT_CTS_EXECUTION_RUNNER',
        'payloadSelectionStatus': 'OPEN_REVIEWED_CTS_PAYLOAD_AND_LAYOUT_REQUIRED',
        'primaryRuntime': 'go-1', 'requiredSpan': None, 'reCapacity': None, 'peCapacity': None,
        'imageDigests': {}, 'sourceCohortHash': None, 'identityEpochEvidence': None,
        'windowReceipt': None,
        'memoryBudgetBytes': 2147483648, 'retentionLimits': {'plannedHistoryLimit': 16},
        'resourceBudgetAppliedOrQualified': False,
        'blockers': ['Selected CTS peer/adapters and exact payload/layout not qualified',
                     'Authenticated current instance discovery and Source/epoch cohort not pinned',
                     'Exact runtime images/build provenance and effective configuration not bound',
                     'Resource/retention budget and restart behavior not qualified',
                     'Exclusive live window not acquired; no fresh execution authorized by this file',
                     'Canonical/factory clone name collisions prevent unreviewed co-loading'],
        'releaseBoundary': {'v003': 'CLOSED_UNCHANGED', 'ci1267': 'ON_HOLD',
                            'mosquitto': 'REMAINING_WORK_OPEN'},
        'executionQualified': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--as-of', required=True, help='Explicit UTC preparation timestamp for reproducibility')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    parsed = datetime.datetime.fromisoformat(args.as_of.replace('Z', '+00:00'))
    if parsed.utcoffset() != datetime.timedelta(0):
        parser.error('--as-of must carry UTC offset')
    value = prepare(args.root, args.as_of)
    if args.out.exists():
        parser.error('Refusing to overwrite an existing baseline')
    args.out.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps({'status': value['status'], 'artifacts': len(value['artifacts']),
                      'cohortCounts': [c['machineCount'] for c in value['cohorts']],
                      'coLoadNameCollisions': len(value['coLoadNameCollisions'])}))


if __name__ == '__main__':
    main()
