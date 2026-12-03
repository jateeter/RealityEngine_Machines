import json
from pathlib import Path
import shutil
import tempfile
import unittest
from verify_transactive_release import ROOT, check


class TransactiveReleaseTests(unittest.TestCase):
    def fixture(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for rel in ['assets/cts-integration-profile.json', 'assets/transactive-source-baseline.json',
                    'assets/nist-reference-build.json', 'acceptance/transactive-release-workplan.json',
                    'acceptance/completion-workplan.json']:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, path)
        return root

    def mutate(self, rel, fn):
        root = self.fixture()
        path = root / rel
        data = json.loads(path.read_text())
        fn(data)
        path.write_text(json.dumps(data))
        return check(root)

    def test_baseline(self):
        self.assertEqual(check(), [])

    def test_weak_scope(self):
        for key, value in [('requiredHardware','PHYSICAL'), ('genericTemplatesAllowed',False), ('liveFinancialExecution',True)]:
            self.assertTrue(self.mutate('assets/cts-integration-profile.json', lambda d: d['completion'].update({key:value})))

    def test_missing_case_and_cts_mandatory_facet(self):
        for fn in [lambda d:d['completion']['caseIds'].pop(), lambda d:d['ctsFacets'].remove('Tender'),
                   lambda d:d['conformanceDeclarations'].pop(), lambda d:d['binding'].update(standardizedByOasis=True)]:
            self.assertTrue(self.mutate('assets/cts-integration-profile.json', fn))

    def test_expiry_and_acceptance_cannot_be_bypassed(self):
        for index, dependency in [(5,'R03'), (8,'R08')]:
            self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json', lambda d:d['stages'][index]['dependsOn'].remove(dependency)))

    def test_cycles_and_duplicate_stages_rejected(self):
        for fn in [lambda d:d['stages'][0]['dependsOn'].append('R09'),lambda d:d['stages'].append(d['stages'][0])]:
            self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json',fn))

    def test_source_pin_and_owner_deferral_cannot_silently_change(self):
        self.assertTrue(self.mutate('assets/nist-reference-build.json',lambda d:d['reference'].update(commit='0'*40)))
        self.assertTrue(self.mutate('assets/cts-integration-profile.json',lambda d:d['middleware'].update(referenceExecutionRequiredForV003=True)))

    def test_deferral_does_not_weaken_acceptance(self):
        self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json',lambda d:d['referenceExecutionPolicy'].update(requiredForV003=True)))
        self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json',lambda d:d['referenceExecutionPolicy']['retainedRequirements'].remove('all 43 integrated cases')))

    def test_parent_crosswalk_drift_rejected(self):
        self.assertTrue(self.mutate('acceptance/completion-workplan.json',lambda d:d['workstreams'][3].update(transactiveStageIds=[])))

    def test_release_alignment_and_current_reference_deferral(self):
        self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json',
                        lambda d: d.update(targetReleaseMilestone='release-v0.0.3')))
        self.assertTrue(self.mutate('acceptance/transactive-release-workplan.json',
                        lambda d: d['referenceExecutionPolicy'].update(requiredForTargetRelease=True)))


if __name__ == '__main__':
    unittest.main()
