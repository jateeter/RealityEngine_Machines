import json
from pathlib import Path
import tempfile
import unittest
from prepare_tn2387_baseline import artifact, corpus_cohort


class BaselinePins(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = self.root / 'machines'; self.folder.mkdir()
        self.machine = self.folder / 'fixture.json'
        self.write(7)

    def write(self, offset):
        self.machine.write_text(json.dumps({'machine': {'name': 'fixture', 'perceptualMapping': {
            'input': {'offset': offset, 'length': 2}, 'output': {'offset': 11, 'length': 1}}}}))

    def test_source_and_layout_drift_are_separate(self):
        before = corpus_cohort(self.root, 'machines')
        data = json.loads(self.machine.read_text()); data['comment'] = 'provenance-only change'
        self.machine.write_text(json.dumps(data))
        after = corpus_cohort(self.root, 'machines')
        self.assertNotEqual(before['corpusHash'], after['corpusHash'])
        self.assertEqual(before['addressLayoutHash'], after['addressLayoutHash'])
        self.write(9)
        self.assertNotEqual(before['addressLayoutHash'], corpus_cohort(self.root, 'machines')['addressLayoutHash'])

    def test_declared_span_is_not_count(self):
        value = corpus_cohort(self.root, 'machines')
        self.assertEqual(value['machineCount'], 1)
        self.assertEqual(value['requiredDeclaredRegionSpan'], 12)

    def test_invalid_mapping_refused(self):
        self.write(True)
        with self.assertRaisesRegex(ValueError, 'Invalid machine region'):
            corpus_cohort(self.root, 'machines')

    def test_linked_input_refused(self):
        (self.root / 'linked').symlink_to(self.machine)
        with self.assertRaisesRegex(ValueError, 'Unsafe or missing input'):
            artifact(self.root, self.root / 'linked')


if __name__ == '__main__':
    unittest.main()
