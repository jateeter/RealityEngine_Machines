import copy
import json
from pathlib import Path
import tempfile
import unittest
from build_tn2387_crosswalk import load_source
from verify_tn2387_crosswalk import check, ROOT


class CrosswalkGuard(unittest.TestCase):
    def setUp(self):
        folder = ROOT / 'acceptance/tn2387-v004'
        self.crosswalk = json.loads((folder / 'cts-operation-type-crosswalk.json').read_text())
        self.review = json.loads((folder / 'cts-uml-type-review.json').read_text())

    def test_recorded_crosswalk(self):
        self.assertEqual(check(self.crosswalk, self.review), [])

    def test_missing_operation_or_type_ref_refused(self):
        self.crosswalk['operations'].pop()
        self.crosswalk['operations'][0]['requestTypes'] = ['not-a-type']
        self.assertEqual(len(check(self.crosswalk, self.review)), 2)

    def test_abstract_base_and_deferred_rfq_cannot_appear_supported(self):
        for operation in self.crosswalk['operations']:
            if operation['id'] == 'EiManageSubscription': operation['projectMethod'] = 'wrong'
            if operation['id'] == 'EiCreateRfq': operation['selection'] = 'SELECTED'
        self.assertEqual(len(check(self.crosswalk, self.review)), 2)

    def test_transaction_composition_not_inheritance(self):
        self.review['transactionStructure']['inheritsTender'] = True
        self.assertIn('Transaction composes a Tender; it does not inherit Tender fields', check(self.crosswalk, self.review))

    def test_no_silent_alias_or_premature_equivalence(self):
        self.review['sourceConflicts'][0]['silentNormalizationAllowed'] = True
        self.crosswalk['editionCrosswalk'][0]['equivalenceClaimed'] = True
        self.crosswalk['operations'][0]['qualified'] = True
        self.assertEqual(len(check(self.crosswalk, self.review)), 3)

    def test_modified_source_cannot_regenerate_crosswalk(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'cts-cs01.html').write_text('untrusted substituted specification')
            with self.assertRaisesRegex(ValueError, 'Source hash mismatch'):
                load_source(Path(directory), 'cs01')


if __name__ == '__main__':
    unittest.main()
