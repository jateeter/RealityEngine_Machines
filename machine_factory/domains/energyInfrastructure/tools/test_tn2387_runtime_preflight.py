import hashlib
from pathlib import Path
import tempfile
import unittest
from tn2387_runtime_preflight import assess


class RuntimePreflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'artifact.json').write_text('{}\n')
        self.sha = hashlib.sha256((self.root / 'artifact.json').read_bytes()).hexdigest()

    def fixture(self):
        value = {name: self.sha for name in (
            'corpusHash', 'configurationHash', 'addressLayoutHash',
            'sourceCohortHash', 'testHarnessHash')}
        value.update(sourceCommits={'fixture': 'a' * 40}, imageDigests={'fixture': 'sha256:' + 'b' * 64},
                     memoryBudgetBytes=1024, retentionLimits={'history': 16},
                     windowReceipt={'windowId': 'fixture', 'principal': 'fixture',
                                    'startsAt': '2027-01-02T00:00:00Z', 'endsAt': '2027-01-02T01:00:00Z',
                                    'evidenceSHA256': self.sha},
                     identityEpochEvidence={'instanceId': 'fixture', 'epoch': 'fixture',
                                            'cohortSHA256': self.sha, 'evidenceSHA256': self.sha},
                     artifacts=[{'path': 'artifact.json', 'sha256': self.sha}],
                     configurationApplied=True, resourceBudgetAppliedOrQualified=True,
                     payloadSelectionStatus='PINNED_REVIEWED')
        return dict(value, targetRelease='V0.0.4', freePorts=True,
                    requiredSpan=20206, reCapacity=20206, peCapacity=20212)

    def test_slack_valid_but_never_qualification(self):
        result = assess(self.fixture(), self.root)
        self.assertEqual(result['failures'], [])
        self.assertFalse(result['executionQualified'])

    def test_undersized_either_side_refused(self):
        for key in ('reCapacity', 'peCapacity'):
            value = self.fixture(); value[key] = 20203
            self.assertIn(key.upper(), assess(value, self.root)['failures'])

    def test_absent_pins_window_and_epoch_refused(self):
        value = self.fixture()
        for key in ('sourceCohortHash', 'windowReceipt', 'identityEpochEvidence'):
            del value[key]
        self.assertEqual(len(assess(value, self.root)['failures']), 3)

    def test_wrong_release_and_free_ports_refused(self):
        value = self.fixture(); value.update(targetRelease='V0.0.3', freePorts=False)
        self.assertEqual(len(assess(value, self.root)['failures']), 2)

    def test_invalid_dimension_refused(self):
        for span in (True, 0, -1, '20206', None):
            value = self.fixture(); value['requiredSpan'] = span
            self.assertIn('REQUIRED_SPAN', assess(value, self.root)['failures'])

    def test_placeholder_hash_and_mutable_image_tag_refused(self):
        value = self.fixture(); value['corpusHash'] = 'pending'; value['imageDigests'] = {'broker': 'latest'}
        self.assertIn('INVALID_corpusHash', assess(value, self.root)['failures'])
        self.assertIn('INVALID_imageDigests', assess(value, self.root)['failures'])

    def test_invalid_memory_and_retention_refused(self):
        value = self.fixture(); value['memoryBudgetBytes'] = True; value['retentionLimits'] = {'history': 0}
        self.assertIn('INVALID_memoryBudgetBytes', assess(value, self.root)['failures'])
        self.assertIn('INVALID_retentionLimits', assess(value, self.root)['failures'])

    def test_hash_tamper_refused(self):
        value = self.fixture(); (self.root / 'artifact.json').write_text('changed')
        self.assertIn('ARTIFACT_HASH_MISMATCH', assess(value, self.root)['failures'])

    def test_parent_absolute_duplicate_and_link_refused(self):
        for path in ('../escape', '/tmp/escape', '.git/config', './artifact.json', 'a\\b'):
            value = self.fixture(); value['artifacts'][0]['path'] = path
            self.assertIn('UNSAFE_OR_DUPLICATE_ARTIFACT', assess(value, self.root)['failures'])
        value = self.fixture(); value['artifacts'] *= 2
        self.assertIn('UNSAFE_OR_DUPLICATE_ARTIFACT', assess(value, self.root)['failures'])
        (self.root / 'link').symlink_to(self.root / 'artifact.json')
        value = self.fixture(); value['artifacts'][0]['path'] = 'link'
        self.assertIn('MISSING_OR_LINKED_ARTIFACT', assess(value, self.root)['failures'])

    def test_missing_artifact_root_or_file_refused(self):
        self.assertIn('ARTIFACT_ROOT_REQUIRED', assess(self.fixture())['failures'])
        value = self.fixture(); value['artifacts'][0]['path'] = 'missing'
        self.assertIn('MISSING_OR_LINKED_ARTIFACT', assess(value, self.root)['failures'])

    def test_unreviewed_payload_refused(self):
        value = self.fixture(); value['payloadSelectionStatus'] = 'CANDIDATE'
        self.assertIn('PAYLOAD_SELECTION_UNREVIEWED', assess(value, self.root)['failures'])

    def test_nonobject_refused(self):
        self.assertEqual(assess([])['failures'], ['OBJECT_REQUIRED'])

    def test_planned_configuration_is_not_applied_evidence(self):
        value = self.fixture(); value['configurationApplied'] = False
        self.assertIn('UNCONFIRMED_configurationApplied', assess(value, self.root)['failures'])

    def test_inverted_window_and_wrong_cohort_refused(self):
        value = self.fixture()
        value['windowReceipt']['endsAt'] = '2026-01-01T00:00:00Z'
        value['identityEpochEvidence']['cohortSHA256'] = '0' * 64
        self.assertIn('INVALID_WINDOW_INTERVAL', assess(value, self.root)['failures'])
        self.assertIn('IDENTITY_COHORT_MISMATCH', assess(value, self.root)['failures'])


if __name__ == '__main__':
    unittest.main()
