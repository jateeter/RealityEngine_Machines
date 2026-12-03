import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile
from audit_oasis_archive import audit


class ArchiveAuditTests(unittest.TestCase):
    def check_archive(self, members):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                for name, data in members:
                    archive.writestr(name, data)
            return audit(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_case_and_backslash_are_recorded_without_mutation(self):
        result = self.check_archive([
            ('xsd/EIClasses.xsd', '<schema/>'),
            ('wsdl/service.wsdl', '<schema><import schemaLocation="..\\xsd\\EiClasses.xsd"/></schema>')])
        item = next(row for row in result['artifacts'] if row['path'].endswith('service.wsdl'))['imports'][0]
        self.assertEqual(item['status'], 'CASE_ALIAS_REQUIRED')
        self.assertTrue(item['backslashAliasRequired'])
        self.assertFalse(result['schemaClosureComplete'])
        self.assertFalse(result['domainAdmission'])

    def test_external_import_never_fetched(self):
        result = self.check_archive([('a.xsd', '<schema><import schemaLocation="https://invalid.example/a.xsd"/></schema>')])
        self.assertEqual(len(result['externalLocations']), 1)

    def test_traversal_rejected(self):
        with self.assertRaises(ValueError):
            self.check_archive([('../a.xsd', '<schema/>')])

    def test_dtd_rejected(self):
        with self.assertRaises(ValueError):
            self.check_archive([('a.xsd', '<!DOCTYPE a [<!ENTITY x "payload">]><a/>')])

    def test_import_escape_rejected(self):
        with self.assertRaises(ValueError):
            self.check_archive([('a.xsd', '<schema><import schemaLocation="../outside.xsd"/></schema>')])

    def test_wrong_digest_rejected(self):
        with tempfile.NamedTemporaryFile() as file:
            file.write(b'not pinned'); file.flush()
            with self.assertRaises(ValueError):
                audit(file.name)


if __name__ == '__main__':
    unittest.main()
