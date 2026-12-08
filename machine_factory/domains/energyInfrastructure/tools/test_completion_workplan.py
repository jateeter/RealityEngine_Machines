import json
import hashlib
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
        self.assertEqual(len(d['normativeReviewPendingStandardIds']), 50)
        self.assertEqual(len(d['unrunCaseIds']), 38)
        self.assertEqual(len(d['planningBaselineNotRunCaseIds']),43)
        self.assertFalse(d['authenticAdmissionVerified'])
        self.assertEqual(d['candidateExecutionHistory']['latest']['pendingReviewCaseIds'],['AC26','AC27','AC28','AC29','AC33'])
        self.assertEqual(d['candidateExecutionHistory']['historicalFailedCaseIds'],['AC33'])
        self.assertEqual(len(d['candidateExecutionHistory']['latest']['blockedCaseIds']),38)

    def test_independent_certification_cannot_be_disabled_or_assumed(self):
        self.assertFalse(report()['specialistCertification']['verified'])
        for change in ({'requiredForCompletion':False},{'acceptedAssuranceClasses':['SYNTHETIC_TEST']},{'testCredentialsAcceptedForRelease':True}):
            root=self.fixture()
            self.mutate(root,'acceptance/specialist-certification-policy.json',lambda p:p.update(change))
            self.assertTrue(check(root))

    def test_supplement_cannot_disable_certification_or_promote_admission(self):
        for change in ({'certificateIssued':True},{'domainAdmission':True}):
            root=self.fixture()
            self.mutate(root,'assets/specialist-integration-compliance.json',lambda p:p.update(change))
            self.assertTrue(check(root))
        root=self.fixture()
        self.mutate(root,'assets/specialist-integration-compliance.json',lambda p:p['certification'].update(requiredForCompletion=False))
        self.assertTrue(check(root))

    def test_changed_execution_hash_is_not_silently_blessed(self):
        root=self.fixture()
        self.mutate(root,'acceptance/boundary-execution-results.json',lambda d:d['counts'].update(EXECUTED_PASS_PENDING_REVIEW=43))
        self.assertTrue(check(root))

    def test_rehashed_forged_counts_coverage_and_admission_are_rejected(self):
        for mutation in [lambda d:d['counts'].update(EXECUTED_PASS_PENDING_REVIEW=43),
                         lambda d:d['cases'].pop(),lambda d:d.update(admissionVerified=True),
                         lambda d:d['cases'][0].update(executionStatus='PASS')]:
            root=self.fixture();rel='acceptance/boundary-execution-results.json';self.mutate(root,rel,mutation)
            path=root/'acceptance/execution-history.json';index=json.loads(path.read_text());index['entries'][-1]['sha256']=hashlib.sha256((root/rel).read_bytes()).hexdigest();path.write_text(json.dumps(index))
            self.assertTrue(check(root))

    def test_duplicated_execution_and_path_escape_are_rejected(self):
        for mutation in [lambda d:d['entries'].append(d['entries'][0]),
                         lambda d:d['entries'][0].update(path='acceptance/../../outside.json'),
                         lambda d:d.update(authenticAdmissionVerified=True)]:
            root=self.fixture();self.mutate(root,'acceptance/execution-history.json',mutation)
            self.assertTrue(check(root))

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
