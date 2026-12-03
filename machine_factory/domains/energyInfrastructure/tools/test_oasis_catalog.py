import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path
import tempfile
import unittest
from build_oasis_catalog import build

XSD = 'http://www.w3.org/2001/XMLSchema'


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rows = []

    def artifact(self, path, body='<xs:schema xmlns:xs="'+XSD+'"/>'):
        file = self.root / ('source'+str(len(self.rows))+'.xsd')
        file.write_text(body)
        row = {'url':'https://docs.oasis-open.org/'+path,'path':str(file), 'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
        self.rows.append(row)
        return row

    def test_same_basename_in_distinct_directories_stays_distinct(self):
        self.artifact('a/basicTypes.xsd', '<xs:schema xmlns:xs="'+XSD+'" targetNamespace="urn:a"/>')
        self.artifact('b/basicTypes.xsd', '<xs:schema xmlns:xs="'+XSD+'" targetNamespace="urn:b"/>')
        out = self.root/'out';result = build(self.rows,out)
        self.assertEqual(result['artifactCount'],2)
        self.assertIn('urn:a',(out/'docs.oasis-open.org/a/basicTypes.xsd').read_text())
        self.assertIn('urn:b',(out/'docs.oasis-open.org/b/basicTypes.xsd').read_text())
        self.assertFalse(result['schemaClosureApproved'])

    def test_case_backslash_alias_preserves_source_bytes(self):
        row=self.artifact('xsd/EIClasses.xsd')
        wsdl=self.artifact('wsdl/peer.wsdl', '<description xmlns="http://www.w3.org/ns/wsdl"><types><xs:schema xmlns:xs="'+XSD+'"><xs:import schemaLocation="..\\xsd\\EiClasses.xsd"/></xs:schema></types></description>')
        out=self.root/'out';result=build(self.rows,out)
        self.assertEqual(result['edges'][0]['status'],'RESOLVED_EXPLICIT_ALIAS')
        self.assertEqual((out/'docs.oasis-open.org/wsdl/peer.wsdl').read_bytes(),Path(wsdl['path']).read_bytes())
        self.assertEqual(result['unresolvedCount'],0)

    def test_legacy_catalog_identifier_comes_from_pinned_source(self):
        metadata=Path(__file__).resolve().parents[1]/'acceptance/oasis-archive-audit.json'
        declared=next(url for url in json.loads(metadata.read_text())['externalLocations'] if url.endswith('/emix.xsd'))
        self.artifact('source.xsd','<xs:schema xmlns:xs="'+XSD+'"><xs:import schemaLocation="'+declared+'"/></xs:schema>')
        self.artifact('emix/emix/v1.0/csprd04/xsd/emix.xsd')
        out=self.root/'out';result=build(self.rows,out)
        self.assertEqual(result['unresolvedCount'],0)
        catalog=ET.parse(out/'catalog.xml')
        self.assertTrue(any(e.get('name')==declared for e in catalog.getroot()))

    def test_missing_dependency_remains_unresolved(self):
        self.artifact('a.xsd','<xs:schema xmlns:xs="'+XSD+'"><xs:import schemaLocation="missing.xsd"/></xs:schema>')
        result=build(self.rows,self.root/'out')
        self.assertEqual(result['unresolvedCount'],1)
        self.assertFalse(result['schemaCompilationExecuted'])

    def test_digest_failure_leaves_no_output(self):
        row=self.artifact('a.xsd');row['sha256']='0'*64
        with self.assertRaises(ValueError):build(self.rows,self.root/'out')
        self.assertFalse((self.root/'out').exists())

    def test_case_ambiguity_leaves_no_output(self):
        self.artifact('a.xsd');self.artifact('A.xsd')
        with self.assertRaises(ValueError):build(self.rows,self.root/'out')
        self.assertFalse((self.root/'out').exists())

    def test_traversal_and_unapproved_host_refused(self):
        row=self.artifact('a.xsd')
        for url in ['https://docs.oasis-open.org/%2e%2e/a.xsd','https://invalid.example/a.xsd']:
            row['url']=url
            with self.assertRaises(ValueError):build(self.rows,self.root/'out')

    def test_dtd_and_existing_output_refused(self):
        row=self.artifact('a.xsd','<!DOCTYPE a><a/>')
        with self.assertRaises(ValueError):build(self.rows,self.root/'out')
        self.rows=[];self.artifact('a.xsd');(self.root/'out').mkdir()
        with self.assertRaises(ValueError):build(self.rows,self.root/'out')


if __name__ == '__main__':
    unittest.main()
