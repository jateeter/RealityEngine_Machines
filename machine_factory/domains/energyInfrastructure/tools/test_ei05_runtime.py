import json
from pathlib import Path
import tempfile
import unittest
from qualify_ei05_runtime import receipt, supplier, verify_unchanged


class RuntimeProvenanceTests(unittest.TestCase):
    def test_source_substitution_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'peer.py';p.write_text('original')
            original=receipt(p);verify_unchanged([original]);p.write_text('modified')
            with self.assertRaisesRegex(ValueError,'changed during execution'):verify_unchanged([original])

    def test_supplier_composition_and_license_are_required(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'sbom.spdx.json').write_text(json.dumps({'spdxVersion':'SPDX-2.3','packages':[{'name':'fixture'}]}))
            with self.assertRaisesRegex(ValueError,'license'):supplier(p)
            (p/'LICENSE').write_text('fixture license');(p/'INSTALL_RECEIPT.json').write_text('{}')
            s=supplier(p);self.assertEqual(s['packageCount'],1);self.assertEqual(s['approval'],'PENDING_INDEPENDENT_REVIEW')
            (p/'sbom.spdx.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'SPDX'):supplier(p)
