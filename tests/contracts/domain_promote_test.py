"""Offline synthetic contract tests for approve-domain.sh promote and check-deployments."""
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/domain-approval'))
spec_d = importlib.util.spec_from_file_location('domain_deployment_p', ROOT / 'scripts/domain-approval/deployment.py')
d = importlib.util.module_from_spec(spec_d); spec_d.loader.exec_module(d)
sys.modules['deployment'] = d
spec_p = importlib.util.spec_from_file_location('domain_promote', ROOT / 'scripts/domain-approval/promote.py')
p = importlib.util.module_from_spec(spec_p); spec_p.loader.exec_module(p)


def _machine_doc(machine_id: str, domain: str, version: str = '1.0.0') -> str:
    return json.dumps({
        'version': version,
        'machine': {
            'id': machine_id,
            'name': machine_id,
            'metadata': {'category': domain},
            'sequences': [{'id': 's1'}],
            'perceptualMapping': {'output': {'offset': 0, 'length': 1}},
        },
    })


class PromoteTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(); self.addCleanup(td.cleanup)
        self.repo = Path(td.name)
        self.domain = 'unit'
        self.target = self.repo / 'machines/domains' / self.domain
        self.target.mkdir(parents=True)
        self.m1 = self.target / 'One.json'
        self.m1.write_text(_machine_doc('One', self.domain, '1.0.0'))
        (self.repo / 'domains').mkdir()
        (self.repo / 'domains/domain-manifest.json').write_text(
            json.dumps({'domains': {self.domain: {'status': 'accepted'}}})
        )
        # Retained factory asset must remain untouched by promote.
        self.factory_asset = self.repo / 'machine_factory/domains' / self.domain / 'tools/retained.txt'
        self.factory_asset.parent.mkdir(parents=True)
        self.factory_asset.write_text('keep me')
        # Approval ledger represents the separate approval record (must NEVER be touched by rollback).
        self.ledger = self.repo / 'domains/approvals' / self.domain / '1.0.0/run-1.json'
        self.ledger.parent.mkdir(parents=True)
        self.ledger.write_text('{"state":"PREPARED_PENDING_GITHUB_REVIEW"}')

        self.counter = patch.object(d, 'check_counts')
        self.check_counts = self.counter.start()
        self.addCleanup(self.counter.stop)

    def _approval_bytes(self, version='1.0.0', machines=None, state='APPROVED_MERGED'):
        if machines is None:
            machines = {f'domains/{self.domain}/One.json': d.filehash(self.m1)}
        obj = {
            'schemaVersion': '1.0.0',
            'state': state,
            'domain': self.domain,
            'version': version,
            'runId': '11111111-1111-1111-1111-111111111111',
            'mergeCommit': 'a' * 40,
            'tag': f'domain/{self.domain}/v{version}',
            'candidateMachines': machines,
        }
        return (json.dumps(obj, sort_keys=True, indent=2) + '\n').encode()

    def _promote(self, *, version='1.0.0', dv=None, source_dir=None, write=False, json_output=False,
                 tag_checker=None, approval_fetcher=None, production_verifier=None,
                 downstream_checker=None, downstream_rebuilder=None):
        buf = io.StringIO()
        res = p.promote(
            self.repo, self.domain, version,
            deployment_version=dv,
            source_dir=source_dir,
            write=write,
            json_output=json_output,
            origin_slug='owner/RealityEngine_Machines',
            tag_checker=tag_checker or (lambda r, t: 'a' * 40),
            approval_fetcher=approval_fetcher or (lambda r, o, t: self._approval_bytes(version)),
            production_verifier=production_verifier or (lambda ev: None),
            downstream_checker=downstream_checker or (lambda r: {'machinesDerived': {'status': 'CURRENT', 'stale': []}}),
            downstream_rebuilder=downstream_rebuilder,
            stream=buf,
        )
        return res, buf.getvalue()

    def test_dry_run_writes_nothing_and_emits_schema_valid_ndjson(self):
        res, raw = self._promote(write=False, json_output=True)
        self.assertEqual(res['state'], 'DRY_RUN')
        self.assertFalse((self.repo / 'domains/deployments').exists())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments').exists())
        lines = [json.loads(line) for line in raw.strip().splitlines()]
        self.assertGreaterEqual(len(lines), 5)
        self.assertEqual(lines[-1]['step'], 'summary')
        self.assertEqual(lines[-1]['state'], 'DRY_RUN')
        # Validate every emitted NDJSON event against schemas/promote-progress-event.schema.json with Ajv if installed.
        if (ROOT / 'node_modules/ajv').is_dir():
            script = (
                "import Ajv2020 from 'ajv/dist/2020.js';"
                "import addFormats from 'ajv-formats';"
                "import {readFileSync} from 'node:fs';"
                "const ajv = new Ajv2020({strict:false, allErrors:true, allowUnionTypes:true});"
                "(addFormats.default || addFormats)(ajv);"
                "const v = ajv.compile(JSON.parse(readFileSync(process.argv[1], 'utf8')));"
                "for (const line of readFileSync(0, 'utf8').trim().split('\\n')) {"
                "  if (!v(JSON.parse(line))) { console.error(v.errors); process.exit(1); }"
                "}"
            )
            proc = subprocess.run(
                ['node', '--input-type=module', '-e', script, str(ROOT / 'schemas/promote-progress-event.schema.json')],
                input=raw, cwd=str(ROOT), capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_write_promotes_and_repeat_run_is_idempotent(self):
        res1, _ = self._promote(write=True)
        self.assertEqual(res1['state'], 'VERIFIED')
        receipt = self.repo / 'domains/deployments' / self.domain / '1.0.0.json'
        current = self.repo / 'domains/deployments' / self.domain / 'current.json'
        evidence = self.repo / 'machine_factory/domains' / self.domain / 'deployments/1.0.0/approval-evidence.json'
        self.assertTrue(receipt.is_file() and current.is_file() and evidence.is_file())
        self.assertEqual(self.factory_asset.read_text(), 'keep me')
        receipt_hash = d.filehash(receipt)
        # Repeat run is idempotent and preserves exact receipt bytes.
        res2, _ = self._promote(write=True)
        self.assertEqual(res2['state'], 'VERIFIED')
        self.assertEqual(d.filehash(receipt), receipt_hash)

    def test_missing_tag_stops_without_writes(self):
        def missing_tag(r, t):
            raise ValueError('Published approval tag not found on origin: ' + t)
        with self.assertRaisesRegex(ValueError, 'Published approval tag not found'):
            self._promote(write=True, tag_checker=missing_tag)
        self.assertFalse((self.repo / 'domains/deployments').exists())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments').exists())

    def test_release_without_approval_json_stops_without_writes(self):
        def missing_asset(r, o, t):
            raise ValueError(f'Release {t} did not provide approval.json')
        with self.assertRaisesRegex(ValueError, 'approval.json'):
            self._promote(write=True, approval_fetcher=missing_asset)
        self.assertFalse((self.repo / 'domains/deployments').exists())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments').exists())

    def test_approval_for_wrong_version_or_inventory_stops_without_writes(self):
        with self.assertRaisesRegex(ValueError, 'not APPROVED_MERGED'):
            self._promote(write=True, approval_fetcher=lambda r, o, t: self._approval_bytes(version='1.9.0'))
        bad_inv = {f'domains/{self.domain}/One.json': '0' * 64}
        with self.assertRaisesRegex(ValueError, 'inventory differs'):
            self._promote(write=True, approval_fetcher=lambda r, o, t: self._approval_bytes(machines=bad_inv))
        self.assertFalse((self.repo / 'domains/deployments').exists())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments').exists())

    def test_existing_evidence_with_different_bytes_stops_without_overwriting(self):
        self._promote(write=True)
        ev_path = self.repo / 'machine_factory/domains' / self.domain / 'deployments/1.0.0/approval-evidence.json'
        before = ev_path.read_bytes()
        altered = self._approval_bytes() + b' '
        with self.assertRaisesRegex(ValueError, 'Existing approval-evidence.json differs'):
            self._promote(write=True, approval_fetcher=lambda r, o, t: altered)
        self.assertEqual(ev_path.read_bytes(), before)

    def test_failed_post_copy_gate_rolls_back_deployment_only_not_approval(self):
        self.check_counts.side_effect = ValueError('synthetic post-copy gate failure')
        with self.assertRaisesRegex(ValueError, 'post-copy gate failure'):
            self._promote(write=True)
        # Deployment artifacts cleaned up completely
        self.assertFalse((self.repo / 'domains/deployments' / self.domain / '1.0.0.json').exists())
        self.assertFalse((self.repo / 'domains/deployments' / self.domain / 'current.json').exists())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments/1.0.0').exists())
        # Approval ledger untouched (deployment rollback only, NEVER approval rollback)
        self.assertTrue(self.ledger.is_file())
        self.assertEqual(self.factory_asset.read_text(), 'keep me')

    def test_extension_1_0_0_to_1_1_0_allows_minor_bump_and_rejects_major_mismatch_and_stale_extra_file(self):
        # 1. Deploy 1.0.0 cleanly first.
        self._promote(version='1.0.0', write=True)

        # 2. Candidate 1.1.0 adds Two.json (version 1.1.0) alongside existing One.json (version 1.0.0).
        cand = self.repo / 'machine_factory/domains' / self.domain / 'candidate-1.1.0'
        cand.mkdir(parents=True)
        (cand / 'One.json').write_bytes(self.m1.read_bytes())
        (cand / 'Two.json').write_text(_machine_doc('Two', self.domain, '1.1.0'))
        machines_110 = {
            f'domains/{self.domain}/One.json': d.filehash(cand / 'One.json'),
            f'domains/{self.domain}/Two.json': d.filehash(cand / 'Two.json'),
        }
        rebuild_calls = []
        res, _ = self._promote(
            version='1.1.0', source_dir=cand, write=True,
            approval_fetcher=lambda r, o, t: self._approval_bytes(version='1.1.0', machines=machines_110),
            downstream_rebuilder=lambda r, st, force: (rebuild_calls.append(force) or {'rebuilt': ['corpus-index'], 'manualRequired': []}),
        )
        self.assertEqual(res['state'], 'VERIFIED')
        self.assertEqual(rebuild_calls, [True])  # runtime bytes changed -> full-corpus rebuild invoked
        self.assertTrue((self.target / 'Two.json').is_file())
        self.assertEqual(d.read(self.repo / 'domains/deployments' / self.domain / 'current.json')['deploymentVersion'], '1.1.0')

        # 3. Major version mismatch (2.0.0 alongside 1.0.0) must be rejected.
        bad_major = self.repo / 'machine_factory/domains' / self.domain / 'candidate-2.0.0'
        bad_major.mkdir(parents=True)
        (bad_major / 'One.json').write_bytes(self.m1.read_bytes())
        (bad_major / 'Two.json').write_text(_machine_doc('Two', self.domain, '2.0.0'))
        with self.assertRaisesRegex(ValueError, 'major versions must agree'):
            d.package(self.repo, self.domain, '2.0.0', 'PRODUCTION', bad_major, write=False)

        # 4. Stale extra file in target directory must be refused (never silently deleted).
        stale = self.target / 'StaleExtra.json'
        stale.write_text(_machine_doc('StaleExtra', self.domain, '1.1.0'))
        cand_120 = self.repo / 'machine_factory/domains' / self.domain / 'candidate-1.2.0'
        cand_120.mkdir(parents=True)
        (cand_120 / 'One.json').write_bytes(self.m1.read_bytes())
        (cand_120 / 'Two.json').write_text(_machine_doc('Two', self.domain, '1.2.0'))
        machines_120 = {
            f'domains/{self.domain}/One.json': d.filehash(cand_120 / 'One.json'),
            f'domains/{self.domain}/Two.json': d.filehash(cand_120 / 'Two.json'),
        }
        with self.assertRaisesRegex(ValueError, 'Unapproved target files'):
            self._promote(
                version='1.2.0', source_dir=cand_120, write=True,
                approval_fetcher=lambda r, o, t: self._approval_bytes(version='1.2.0', machines=machines_120),
            )
        self.assertTrue(stale.is_file())
        self.assertFalse((self.repo / 'machine_factory/domains' / self.domain / 'deployments/1.2.0').exists())

    def test_check_all_deployments_passes_and_fails_on_seeded_production_drift(self):
        self._promote(write=True)
        summary = d.check_all_deployments(self.repo)
        self.assertEqual(summary['status'], 'OK')
        self.assertEqual(len(summary['verified']), 1)
        self.assertEqual(summary['verified'][0]['domain'], self.domain)
        # Seed a 1-byte drift on the PRODUCTION deployed runtime machine -> must fail hard!
        self.m1.write_text(self.m1.read_text() + '\n')
        with self.assertRaisesRegex(ValueError, 'Deployed runtime has drifted'):
            d.check_all_deployments(self.repo)


if __name__ == '__main__':
    unittest.main()
