import hashlib
from pathlib import Path
import tempfile
import unittest
from verify_cts_payload_evidence import current_input_errors, CLAIMS


class CurrentQualificationGuards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'validator.mjs'
        self.source.write_text('// fixture\n')
        self.receipt = {'kind': 'LOCAL_SYNTHETIC_CTS_PAYLOAD_SCHEMA_QUALIFICATION_NOT_CONFORMANCE',
                        'targetRelease': 'V0.0.4', 'claims': {key: False for key in CLAIMS},
                        'sourceInputs': [{'path': 'validator.mjs', 'sha256': hashlib.sha256(self.source.read_bytes()).hexdigest()}]}

    def test_exact_source_passes(self):
        self.assertEqual(current_input_errors(self.root, self.receipt), [])

    def test_validator_change_fails_instead_of_reusing_prior_test_claim(self):
        self.source.write_text('// changed after qualification\n')
        self.assertTrue(any('CURRENT_CTS_QUALIFICATION_SOURCE_CHANGED' in e for e in current_input_errors(self.root, self.receipt)))

    def test_missing_source_fails(self):
        self.receipt['sourceInputs'][0]['path'] = 'missing.mjs'
        self.assertTrue(current_input_errors(self.root, self.receipt))

    def test_duplicate_and_parent_paths_fail(self):
        self.receipt['sourceInputs'] *= 2
        self.assertTrue(current_input_errors(self.root, self.receipt))
        self.receipt['sourceInputs'] = [{'path': '../escape', 'sha256': '0' * 64}]
        self.assertTrue(current_input_errors(self.root, self.receipt))

    def test_linked_source_fails(self):
        (self.root / 'linked.mjs').symlink_to(self.source)
        self.receipt['sourceInputs'][0]['path'] = 'linked.mjs'
        self.assertTrue(current_input_errors(self.root, self.receipt))

    def test_qualification_cannot_promote_authority(self):
        self.receipt['claims']['authorizationGranted'] = True
        self.assertTrue(current_input_errors(self.root, self.receipt))

    def test_missing_claims_cannot_vacuously_pass(self):
        self.receipt['claims'] = {}
        self.assertTrue(current_input_errors(self.root, self.receipt))


if __name__ == '__main__':
    unittest.main()
