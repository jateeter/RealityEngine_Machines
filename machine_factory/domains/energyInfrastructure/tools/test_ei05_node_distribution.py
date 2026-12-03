import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from verify_ei05_node_distribution import checksum,license_sections,verify

class NodeDistributionTests(unittest.TestCase):
    def test_checksum_requires_unique_exact_filename(self):
        digest='a'*64;text=digest+'  selected.tar.xz\n'+'b'*64+'  other.tar.xz\n'
        self.assertEqual(checksum(text,'selected.tar.xz'),digest)
        for bad in [text+digest+'  selected.tar.xz\n',text.replace('selected.tar.xz','selected.tar.xz.sig'),'invalid  selected.tar.xz']:
            with self.assertRaises(ValueError):checksum(bad,'selected.tar.xz')
    def test_license_pointers_preserve_text_without_inventing_approval(self):
        s='Preamble\n- A is licensed as follows:\nMIT body\n- B is licensed as follows:\nOther body\n'
        sections=license_sections(s);self.assertEqual(len(sections),2)
        self.assertEqual(sections[0]['sha256'],hashlib.sha256(''.join(s.splitlines(keepends=True)[1:3]).encode()).hexdigest())
        self.assertEqual(sections[1]['startLine'],4)
        self.assertEqual(sections[0]['licenseExpression'],'NOASSERTION_REQUIRES_REVIEW')
        with self.assertRaises(ValueError):license_sections('No library inventory')

    def test_archive_binding_rejects_substitution_before_running_node(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);node=root/'installed/bin/node';node.parent.mkdir(parents=True);node.write_bytes(b'fixture binary')
            license=root/'installed/LICENSE';license.write_text('- Fixture is licensed as follows:\nfixture notice\n')
            archive=root/'node-v1.2.3-darwin-arm64.tar.xz'
            with tarfile.open(archive,'w:xz') as tar:
                for relative,data in [('bin/node',node.read_bytes()),('LICENSE',license.read_bytes())]:
                    info=tarfile.TarInfo('node-v1.2.3-darwin-arm64/'+relative);info.size=len(data);tar.addfile(info,io.BytesIO(data))
            checksums=root/'sums';checksums.write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
            with patch('subprocess.check_output',return_value='{"node":"1.2.3"}') as execute:
                self.assertTrue(verify(archive,checksums,node,'v1.2.3')['selectedFileComparisons'][0]['match'])
                execute.reset_mock();node.write_bytes(b'substitution')
                with self.assertRaisesRegex(ValueError,'differs from archive'):verify(archive,checksums,node,'v1.2.3')
                execute.assert_not_called()
                checksums.write_text('0'*64+'  '+archive.name+'\n')
                with self.assertRaisesRegex(ValueError,'checksum mismatch'):verify(archive,checksums,node,'v1.2.3')
                execute.assert_not_called()
