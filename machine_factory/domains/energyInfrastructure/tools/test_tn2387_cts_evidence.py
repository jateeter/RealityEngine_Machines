import hashlib
from pathlib import Path
import tempfile
import unittest
from verify_cts_payload_evidence import current_input_errors, index_errors, CLAIMS, INDEX_CLAIMS


class CurrentQualificationGuards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'validator.mjs'
        self.source.write_text('// fixture\n')
        self.receipt = {'kind': 'LOCAL_SYNTHETIC_CTS_PAYLOAD_SCHEMA_QUALIFICATION_NOT_CONFORMANCE',
                        'targetRelease': 'V0.0.4', 'claims': {key: False for key in CLAIMS},
                        'sourceInputs': [{'path': 'validator.mjs', 'sha256': hashlib.sha256(self.source.read_bytes()).hexdigest()}],
                        'repositoryInputs': []}
        for name in ('package.json', 'package-lock.json'):
            (self.root / name).write_text('{}\n')
            self.receipt['repositoryInputs'].append({'path': name, 'sha256': hashlib.sha256((self.root / name).read_bytes()).hexdigest()})

    def test_exact_source_passes(self):
        self.assertEqual(current_input_errors(self.root, self.receipt, self.root), [])

    def test_validator_change_fails_instead_of_reusing_prior_test_claim(self):
        self.source.write_text('// changed after qualification\n')
        self.assertTrue(any('CURRENT_CTS_QUALIFICATION_SOURCE_CHANGED' in e for e in current_input_errors(self.root, self.receipt, self.root)))

    def test_missing_source_fails(self):
        self.receipt['sourceInputs'][0]['path'] = 'missing.mjs'
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_duplicate_and_parent_paths_fail(self):
        self.receipt['sourceInputs'] *= 2
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))
        self.receipt['sourceInputs'] = [{'path': '../escape', 'sha256': '0' * 64}]
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_linked_source_fails(self):
        (self.root / 'linked.mjs').symlink_to(self.source)
        self.receipt['sourceInputs'][0]['path'] = 'linked.mjs'
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_qualification_cannot_promote_authority(self):
        self.receipt['claims']['authorizationGranted'] = True
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_missing_claims_cannot_vacuously_pass(self):
        self.receipt['claims'] = {}
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_dependency_lock_change_invalidates_current_evidence(self):
        (self.root / 'package-lock.json').write_text('{"changed": true}\n')
        self.assertTrue(any('CURRENT_CTS_QUALIFICATION_SOURCE_CHANGED: package-lock.json' in e
                            for e in current_input_errors(self.root, self.receipt, self.root)))

    def test_dependency_inputs_cannot_be_omitted(self):
        self.receipt['repositoryInputs'] = []
        self.assertTrue(current_input_errors(self.root, self.receipt, self.root))

    def test_index_exact_shape_passes(self):
        self.assertEqual(index_errors({'kind': 'CTS_QUALIFICATION_CURRENT_AND_HISTORICAL_EVIDENCE_INDEX',
                                      'targetRelease': 'V0.0.4', 'claims': {key: False for key in INDEX_CLAIMS}}), [])

    def test_index_empty_missing_extra_or_non_boolean_claims_fail(self):
        valid = {key: False for key in INDEX_CLAIMS}
        for claims in ({}, {key: False for key in INDEX_CLAIMS if key != 'domainAdmission'},
                       dict(valid, extra=False), dict(valid, domainAdmission=0), dict(valid, domainAdmission=True)):
            with self.subTest(claims=claims):
                self.assertTrue(index_errors({'kind': 'CTS_QUALIFICATION_CURRENT_AND_HISTORICAL_EVIDENCE_INDEX',
                                              'targetRelease': 'V0.0.4', 'claims': claims}))

    def test_index_kind_cannot_be_substituted(self):
        self.assertTrue(index_errors({'kind': 'OTHER', 'targetRelease': 'V0.0.4',
                                      'claims': {key: False for key in INDEX_CLAIMS}}))


if __name__ == '__main__':
    unittest.main()
