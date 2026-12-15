from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import unittest
from ac01_review_overlay import ROOT, build_overlay, PLAN


class OverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.temp.name) / 'repo'
        cls.root = cls.repo / 'machine_factory/domains/energyInfrastructure'
        shutil.copytree(ROOT, cls.root, ignore=shutil.ignore_patterns('node_modules', '__pycache__'))
        for name in ('r01-c02-boundary-evidence.json', 'r06-nominal-reconciliation-evidence.json'):
            dst = cls.repo / 'docs/handoffs/energy-infrastructure' / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT.parents[2] / 'docs/handoffs/energy-infrastructure' / name, dst)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @contextmanager
    def changed(self, name, edit, rebind=False):
        p = self.root / name;original = p.read_bytes();plan = (self.root / PLAN).read_bytes()
        value = json.loads(original);edit(value);p.write_text(json.dumps(value))
        if rebind:
            v = json.loads(plan);v['sourcePins'][name] = hashlib.sha256(p.read_bytes()).hexdigest()
            (self.root / PLAN).write_text(json.dumps(v))
        try:yield
        finally:p.write_bytes(original);(self.root / PLAN).write_bytes(plan)

    def test_current_conditions_and_pending_parents(self):
        v = build_overlay(self.root);rows = {x['id']: x for x in v['conditions']}
        self.assertEqual(len(rows), 39);self.assertEqual(len(v['criteria']), 10)
        self.assertEqual(rows['R06-C04']['status'], 'SATISFIED_EXACT_PINNED_NOMINAL_SCOPE')
        self.assertEqual(rows['R01-C02']['status'], 'NOMINAL_RESTRICTION_ACCEPTED_NOT_BROADER_CLOSURE')
        self.assertEqual(rows['R07-C01']['status'], 'ACKNOWLEDGED_ONGOING')
        self.assertEqual(rows['R08-C05']['status'], 'OPEN')
        self.assertEqual(v['pendingParentReviews'], ['R%02d' % n for n in range(2, 9)])
        self.assertFalse(v['executionAuthorized']);self.assertFalse(v['independentReviewCompleted'])

    def test_read_only_and_deterministic(self):
        paths = [self.root / PLAN, self.root / 'acceptance/ac01-condition-decisions.json', self.root / 'acceptance/cases.json']
        before = [p.read_bytes() for p in paths]
        self.assertEqual(build_overlay(self.root), build_overlay(self.root))
        self.assertEqual(before, [p.read_bytes() for p in paths])

    def test_stale_source_pin_refuses(self):
        with self.changed('assets/ac01-dispatch-scenario.json', lambda v: v.update(engineeringReview='APPROVED')):
            with self.assertRaises(ValueError):build_overlay(self.root)

    def test_owner_evidence_hash_cannot_be_rebound_silently(self):
        with self.changed('acceptance/ac01-r06-c04-owner-disposition.json', lambda v: v.update(evidenceSHA256='0'*64), True):
            with self.assertRaises(ValueError):build_overlay(self.root)

    def test_broadened_owner_scope_refuses(self):
        with self.changed('acceptance/ac01-r06-c04-owner-disposition.json', lambda v: v.update(acceptedScope='ALL_RECOVERY'), True):
            with self.assertRaises(ValueError):build_overlay(self.root)

    def test_independent_review_promotion_refuses(self):
        with self.changed('acceptance/ac01-r06-c04-owner-disposition.json', lambda v: v.update(independentReviewCompleted=True), True):
            with self.assertRaises(ValueError):build_overlay(self.root)

    def test_missing_evidence_refuses(self):
        p = self.repo / 'docs/handoffs/energy-infrastructure/r06-nominal-reconciliation-evidence.json'
        moved = p.with_suffix('.held');p.rename(moved)
        try:
            with self.assertRaises(FileNotFoundError):build_overlay(self.root)
        finally:moved.rename(p)

    def test_missing_criterion_refuses(self):
        with self.changed(PLAN, lambda v: v['criteria'].pop()):
            with self.assertRaises(ValueError):build_overlay(self.root)


if __name__ == '__main__':unittest.main()
