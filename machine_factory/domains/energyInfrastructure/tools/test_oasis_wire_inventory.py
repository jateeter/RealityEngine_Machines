import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from inventory_oasis_wire import inventory, parse, qname, XS, WSDL


class WireInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = 'docs.oasis-open.org/energyinterop/ei/v1.0/os/'
        self.report = {'artifacts': [], 'artifactCount': 0}
        self.audit = {'archiveSHA256': 'fixture', 'artifacts': []}

    def add(self, name, text):
        data = text.encode(); sha = hashlib.sha256(data).hexdigest()
        dest = self.root / (self.base + name)
        dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
        self.report['artifacts'].append({'relativePath': self.base + name, 'sha256': sha})
        self.report['artifactCount'] += 1
        self.audit['artifacts'].append({'path': name, 'sha256': sha})
        return dest

    def schema(self, body=''):
        return '<xs:schema xmlns:xs="' + XS + '" xmlns:t="urn:test" targetNamespace="urn:test">' + body + '</xs:schema>'

    def result(self):
        return inventory(self.root, self.report, self.audit)

    def test_scoped_prefixes_and_implicit_xml_prefix(self):
        tree, contexts = parse(('<a xmlns:t="urn:outer"><b xmlns:t="urn:inner"/><c/></a>').encode())
        self.assertEqual(qname('t:x', contexts[tree[0]]), '{urn:inner}x')
        self.assertEqual(qname('t:x', contexts[tree[1]]), '{urn:outer}x')
        self.assertEqual(qname('xml:lang', contexts[tree]), '{http://www.w3.org/XML/1998/namespace}lang')

    def test_type_resolution_and_missing_dependency(self):
        self.add('xsd/a.xsd', self.schema('<xs:element name="one" type="t:Missing"/><xs:element name="two" type="xs:string"/>'))
        result = self.result()
        self.assertEqual([r['target'] for r in result['unresolvedReferences']], ['{urn:test}Missing'])
        self.assertFalse(result['fullConformance'])

    def test_simple_and_complex_types_share_symbol_space(self):
        self.add('xsd/a.xsd', self.schema('<xs:simpleType name="T"/><xs:element name="one" type="t:T"/>'))
        self.assertEqual(self.result()['unresolvedReferences'], [])

    def test_invalid_prefix_is_finding_not_invented_namespace(self):
        self.add('xsd/a.xsd', self.schema('<xs:element name="one" type="missing:T"/>'))
        self.assertEqual(len(self.result()['invalidSchemaQNames']), 1)

    def test_documentation_is_not_schema_reference(self):
        self.add('xsd/a.xsd', self.schema('<xs:annotation><xs:documentation><sample type="unknown:T"/></xs:documentation></xs:annotation>'))
        self.assertEqual(self.result()['invalidSchemaQNames'], [])

    def test_duplicate_global_definition_recorded(self):
        self.add('xsd/a.xsd', self.schema('<xs:element name="one" type="xs:string"/>'))
        self.add('xsd/b.xsd', self.schema('<xs:element name="one" type="xs:string"/>'))
        self.assertEqual(len(self.result()['duplicateGlobalDefinitions']), 1)

    def test_unbound_message_and_one_way_operation_are_distinct(self):
        self.add('wsdl/one.wsdl', '<w:description xmlns:w="' + WSDL + '" xmlns:xs="' + XS + '" xmlns:t="urn:test" targetNamespace="urn:test"><w:types>' + self.schema('<xs:element name="message" type="xs:string"/><xs:element name="unbound" type="xs:string"/>') + '</w:types><w:interface name="I"><w:operation name="Create" pattern="' + WSDL + '/in-only"><w:input element="t:message"/></w:operation></w:interface></w:description>')
        result = self.result()
        self.assertEqual(result['operationDeclarationCount'], 1)
        self.assertEqual(result['operations'][0]['messages'][0]['element'], '{urn:test}message')
        self.assertEqual(result['inlineMessagesWithoutInterfaceOperation'][0]['element'], '{urn:test}unbound')

    def test_changed_private_bytes_refused(self):
        path = self.add('xsd/a.xsd', self.schema()); path.write_text(self.schema(' '))
        with self.assertRaisesRegex(ValueError, 'digest'): self.result()

    def test_changed_audit_refused(self):
        self.add('xsd/a.xsd', self.schema()); self.audit['artifacts'][0]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'pinned archive'): self.result()

    def test_missing_official_artifact_refused(self):
        self.add('xsd/a.xsd', self.schema()); self.audit['artifacts'].append({'path': 'xsd/missing.xsd', 'sha256': '0' * 64})
        with self.assertRaisesRegex(ValueError, 'Incomplete'): self.result()

    def test_traversal_and_duplicate_paths_refused(self):
        self.add('xsd/a.xsd', self.schema())
        original = copy.deepcopy(self.report)
        self.report['artifacts'][0]['relativePath'] = '../escape.xsd'
        with self.assertRaisesRegex(ValueError, 'Unsafe'): self.result()
        self.report = original
        self.report['artifacts'] *= 2; self.report['artifactCount'] = 2
        with self.assertRaisesRegex(ValueError, 'duplicate'): self.result()

    def test_symlink_refused(self):
        path = self.add('xsd/a.xsd', self.schema()); target = self.root / 'saved.xsd'
        path.rename(target); path.symlink_to(target)
        with self.assertRaisesRegex(ValueError, 'escapes'): self.result()

    def test_dtd_refused(self):
        self.add('xsd/a.xsd', '<!DOCTYPE a>' + self.schema())
        with self.assertRaisesRegex(ValueError, 'DTD'): self.result()


if __name__ == '__main__':
    unittest.main()
