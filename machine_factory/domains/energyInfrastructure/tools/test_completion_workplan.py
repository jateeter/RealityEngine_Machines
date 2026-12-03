import json
from pathlib import Path
import shutil
import tempfile
import unittest
from report_completion import ROOT, report, check


class CompletionWorkplanTests(unittest.TestCase):
    def fixture(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for folder in ['assets', 'examples', 'acceptance']:
            shutil.copytree(ROOT / folder, root / folder)
        shutil.copyfile(ROOT / 'standards-inventory.json', root / 'standards-inventory.json')
        return root

    def mutate(self, root, rel, fn):
        p = root / rel
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    def test_current_diagnostics_never_admit_partial_package(self):
        d = report()
        self.assertEqual(d['closedIssueIdsAtObservation'], ['EI01', 'EI02', 'EI03'])
        self.assertEqual(len(d['openIssueIdsAtObservation']), 21)
        self.assertEqual(len(d['normativeReviewPendingStandardIds']), 47)
        self.assertEqual(len(d['unrunCaseIds']), 43)
        self.assertFalse(d['authenticAdmissionVerified'])

    def test_missing_or_duplicate_workstream_rejected(self):
        for fn in [lambda d: d['workstreams'].pop(), lambda d: d['workstreams'].append(d['workstreams'][0])]:
            r = self.fixture(); self.mutate(r, 'acceptance/completion-workplan.json', fn)
            self.assertTrue(check(r))

    def test_changed_dependency_and_premature_order_rejected(self):
        for fn in [lambda d: d['workstreams'][4].update(dependsOn=[]), lambda d: d['executionOrder'].reverse()]:
            r = self.fixture(); self.mutate(r, 'acceptance/completion-workplan.json', fn)
            self.assertTrue(check(r))

    def test_forged_closed_observation_rejected(self):
        r = self.fixture()
        self.mutate(r, 'acceptance/completion-workplan.json', lambda d: d['workstreams'][3].update(observedIssueState='closed'))
        self.assertTrue(check(r))

    def test_weak_scope_or_missing_required_case_rejected(self):
        for fn in [lambda d: d['completionPolicy'].update(independentReviewRequired=False),
                   lambda d: d['completionPolicy'].update(scopeReductionOrSkippedRequiredCasesAllowed=True),
                   lambda d: d['completionPolicy']['requiredCaseIds'].pop()]:
            r = self.fixture(); self.mutate(r, 'acceptance/completion-workplan.json', fn)
            self.assertTrue(check(r))

    def test_dropped_standard_or_role_template_rejected(self):
        for rel, fn in [('acceptance/coverage-requirements.json', lambda d: d['standardClassCoverage'].pop()),
                        ('assets/asset-class-catalog.json', lambda d: d['genericRoleTemplates'].pop()),
                        ('assets/device-class-catalog.json', lambda d: d['templates'][0].update(standardId='UNKNOWN'))]:
            r = self.fixture(); self.mutate(r, rel, fn)
            self.assertTrue(check(r))

    def test_duplicate_source_template_and_missing_hardware_case_rejected(self):
        for rel, fn in [('assets/device-class-catalog.json', lambda d: d['templates'].append(d['templates'][0])),
                        ('acceptance/coverage-requirements.json', lambda d: d['hardwareCoverage'].pop())]:
            r = self.fixture(); self.mutate(r, rel, fn)
            self.assertTrue(check(r))

    def test_release_retarget_preserves_domain_version_and_completed_history(self):
        d = report()
        self.assertEqual(d['targetReleaseMilestone'], 'release-v0.0.4')
        self.assertEqual(d['plannedDomainVersion'], '0.0.3')
        for fn in [lambda d: d.update(targetReleaseMilestone='release-v0.0.3'),
                   lambda d: d.update(targetDomainVersion='0.0.4'),
                   lambda d: d['releaseScopeObservation']['movedIssueNumbers'].pop(),
                   lambda d: d['workstreams'][0].update(observedMilestone='release-v0.0.4')]:
            root = self.fixture()
            self.mutate(root, 'acceptance/completion-workplan.json', fn)
            self.assertTrue(check(root))


if __name__ == '__main__':
    unittest.main()
