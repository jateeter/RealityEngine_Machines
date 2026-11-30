import json
from pathlib import Path
import shutil
import tempfile
import unittest
from report_completion import ROOT
from verify_fsgim_authority import check


class FsgimAuthorityTests(unittest.TestCase):
    def fixture(self, mutate):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree(ROOT / 'assets', root / 'assets')
        shutil.copyfile(ROOT / 'standards-inventory.json', root / 'standards-inventory.json')
        p = root / 'assets/fsgim-authority-policy.json'
        d = json.loads(p.read_text()); mutate(d); p.write_text(json.dumps(d))
        return root

    def test_owner_selection_matches_existing_context(self):
        self.assertEqual(check(ROOT), [])

    def test_false_equivalence_or_control_waiver_rejected(self):
        for key in ['blanketIeeeIecEquivalenceVerified', 'replacesProtocolSpecificStandards',
                    'sourceRightsGranted', 'controlAuthorityGranted', 'coverageRequirementsWaived']:
            with self.subTest(key=key):
                self.assertTrue(check(self.fixture(lambda d: d['boundaries'].update({key: True}))))

    def test_unqualified_doe_adoption_rejected(self):
        self.assertTrue(check(self.fixture(lambda d: d['doeBuildingStandard'].update(adopted=True))))
        self.assertTrue(check(self.fixture(lambda d: d['doeBuildingStandard'].update(blanketIeeeIecEquivalenceVerified=True))))

    def test_wrong_doe_selection_or_lost_confirmation_rejected(self):
        self.assertTrue(check(self.fixture(lambda d: d['doeBuildingStandard'].update(selectedId='ASHRAE_223'))))
        self.assertTrue(check(self.fixture(lambda d: d['doeBuildingStandard'].update(selectionState='OWNER_CONFIRMATION_PENDING'))))
        self.assertTrue(check(self.fixture(lambda d: d['doeBuildingStandard']['candidates'][0].update(selectionDisposition='OWNER_SELECTED'))))

    def test_native_semantics_and_concept_scope_preserved(self):
        self.assertTrue(check(self.fixture(lambda d: d['nativeDeviceFacet'].update(nativeIdentifiersAndSemanticsPreserved=False))))
        self.assertTrue(check(self.fixture(lambda d: d['umbrella']['conceptScope'].append('CarbonIntensity'))))

    def test_missing_sources_do_not_block_all_work_or_waive_requirements(self):
        self.assertTrue(check(self.fixture(lambda d: d['nonPublicSources'].update(independentImplementationMayContinue=False))))
        self.assertTrue(check(self.fixture(lambda d: d['nonPublicSources'].update(requiredForTheirOwnCoverageClosure=False))))


if __name__ == '__main__':
    unittest.main()
