"""Dependency-free resolver/boundary tests; these do not execute an XSD processor."""
import hashlib
import json
from pathlib import Path
import socket
import tempfile
import unittest
import xml.etree.ElementTree as ET
from probe_xsd11 import PinnedResolver, PinnedOpener, ROOT, bounded_xml, check, deny_network


class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.path=self.root/'one.xsd'
        self.path.write_text('<schema/>');self.sha=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.resolver=PinnedResolver(self.root)

    def test_explicit_identifier_maps_to_verified_local_file(self):
        self.resolver.add('urn:one',self.path,self.sha)
        self.assertEqual(self.resolver('urn:one'),self.path.as_uri())
        self.assertEqual(self.resolver.trace[0]['sha256'],self.sha)

    def test_unlisted_network_and_file_identifiers_refused(self):
        for value in ['https://unlisted.invalid/a.xsd','file:///unlisted.xsd','../escape.xsd']:
            with self.assertRaisesRegex(ValueError,'Unlisted'):self.resolver(value)

    def test_alias_conflict_refused(self):
        self.resolver.add('urn:one',self.path,self.sha)
        other=self.root/'other.xsd';other.write_bytes(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError,'Ambiguous'):self.resolver.add('urn:one',other,self.sha)

    def test_changed_bytes_refused_on_lookup(self):
        self.resolver.add('urn:one',self.path,self.sha);self.path.write_text('<changed/>')
        with self.assertRaisesRegex(ValueError,'changed'):self.resolver('urn:one')

    def test_wrong_digest_refused(self):
        with self.assertRaisesRegex(ValueError,'digest'):self.resolver.add('urn:one',self.path,'0'*64)

    def test_escape_and_symlink_refused(self):
        with self.assertRaisesRegex(ValueError,'escape'):self.resolver.add('urn:one',self.root.parent/'outside.xsd',self.sha)
        link=self.root/'link.xsd';link.symlink_to(self.path)
        with self.assertRaisesRegex(ValueError,'escape'):self.resolver.add('urn:one',link,self.sha)

    def test_dtd_entity_and_utf16_refused(self):
        for text in ['<!DOCTYPE schema><schema/>','<!DOCTYPE schema [<!ENTITY x "value">]><schema/>']:
            self.path.write_text(text)
            with self.assertRaisesRegex(ValueError,'DTD'):bounded_xml(self.path)
        self.path.write_bytes('<schema/>'.encode('utf-16'))
        with self.assertRaises(UnicodeDecodeError):bounded_xml(self.path)

    def test_xinclude_refused(self):
        self.path.write_text('<root xmlns:xi="http://www.w3.org/2001/XInclude"><xi:include href="other"/></root>')
        with self.assertRaisesRegex(ValueError,'XInclude'):bounded_xml(self.path)

    def test_network_guard_blocks_resolution_and_connect(self):
        attempts=[]
        with deny_network(attempts):
            with self.assertRaises(OSError):socket.getaddrinfo('unlisted.invalid',443)
            with socket.socket() as sock:
                with self.assertRaises(OSError):sock.connect(('127.0.0.1',1))
        self.assertEqual(len(attempts),2)

    def test_malformed_xml_refused(self):
        self.path.write_text('<schema>')
        with self.assertRaises(ET.ParseError):bounded_xml(self.path)

    def test_declared_relative_reference_needs_final_pinned_resolution(self):
        self.resolver.add_relative('one.xsd')
        self.assertEqual(self.resolver('one.xsd'),'one.xsd')
        with self.assertRaisesRegex(ValueError,'final'):PinnedOpener(self.resolver).open((self.root/'unlisted.xsd').as_uri())

    def test_opener_serves_only_hash_verified_bytes(self):
        self.resolver.add(self.path.as_uri(),self.path,self.sha)
        with PinnedOpener(self.resolver).open(self.path.as_uri()) as response:
            self.assertEqual(response.read(),b'<schema/>')
        self.path.write_text('<changed/>')
        with self.assertRaisesRegex(ValueError,'changed'):PinnedOpener(self.resolver).open(self.path.as_uri())

    def test_retained_bounded_component_integrity(self):
        self.assertEqual(check(),[])

    def test_retained_result_cannot_fabricate_admission_or_success(self):
        (self.root/'acceptance').mkdir();(self.root/'tools').mkdir()
        for name in ['acceptance/oasis-w04-validator-selection.json','tools/probe_xsd11.py']:
            (self.root/name).write_bytes((ROOT/name).read_bytes())
        source=ROOT/'acceptance/oasis-w04-xsd11-component.json'
        data=json.loads(source.read_text());data['domainAdmission']=True
        dest=self.root/'acceptance/oasis-w04-xsd11-component.json';dest.write_text(json.dumps(data))
        self.assertIn('Component evidence cannot grant full qualification or admission',check(self.root))
        data=json.loads(source.read_text());data['componentCases'][0]['actual']='REJECT';dest.write_text(json.dumps(data))
        self.assertIn('Bounded component outcome drift',check(self.root))


if __name__=='__main__':unittest.main()
