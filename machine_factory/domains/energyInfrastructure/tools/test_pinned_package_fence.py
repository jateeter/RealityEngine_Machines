import hashlib,json,os,tempfile,unittest
from pathlib import Path
from pinned_package_fence import PinnedPackageFence
class PackageFenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'root';self.root.mkdir();(self.root/'nested').mkdir();self.asset=self.root/'nested/asset';self.asset.write_bytes(b'original')
        self.manifest=self.root/'asset-manifest.json';self.manifest.write_text(json.dumps({'files':[{'path':'nested/asset','bytes':8,'sha256':hashlib.sha256(b'original').hexdigest()}]}));self.fence=PinnedPackageFence(self.root);self.addCleanup(self.fence.close)
    def test_every_snapshot_rehashes_bytes_even_if_size_and_mtime_restored(self):
        before=self.asset.stat();self.asset.write_bytes(b'modified');os.utime(self.asset,ns=(before.st_atime_ns,before.st_mtime_ns))
        with self.assertRaises(ValueError):self.fence.snapshot()
        self.asset.write_bytes(b'original')
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_parent_swap_with_identical_bytes_is_rejected(self):
        (self.root/'nested').rename(self.root/'old');(self.root/'nested').mkdir();(self.root/'nested/asset').write_bytes(b'original')
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_symlink_leaf_and_parent_are_rejected(self):
        self.asset.rename(self.root/'other');self.asset.symlink_to(self.root/'other')
        with self.assertRaises(OSError):self.fence.snapshot()
    def test_root_replacement_is_rejected(self):
        self.root.rename(self.root.with_name('old-root'));self.root.mkdir()
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_manifest_change_and_oversized_asset_are_rejected(self):
        self.manifest.write_text(self.manifest.read_text()+' ')
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_unsafe_manifest_and_early_symlink_cannot_be_pinned(self):
        self.manifest.write_text(json.dumps({'files':[{'path':'../outside','bytes':0,'sha256':'0'*64}]}))
        with self.assertRaises(ValueError):PinnedPackageFence(self.root)
    def test_parent_swap_during_read_cannot_escape_final_directory_check(self):
        original=self.fence._read
        def swapping(directory,name,bound):
            if name=='asset':
                (self.root/'nested').rename(self.root/'old');(self.root/'nested').mkdir();(self.root/'nested/asset').write_bytes(b'original')
            return original(directory,name,bound)
        self.fence._read=swapping
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_oversized_and_nonregular_asset_fail_without_unbounded_read(self):
        self.asset.write_bytes(b'original-more')
        with self.assertRaises(ValueError):self.fence.snapshot()
    def test_subset_is_explicit_and_does_not_claim_unchecked_assets(self):
        result=self.fence.snapshot({'nested/asset'});self.assertEqual(set(result),{'asset-manifest.json','nested/asset'})
        self.asset.write_bytes(b'modified')
        with self.assertRaises(ValueError):self.fence.snapshot({'nested/asset'})
    def test_unknown_subset_is_not_silently_ignored(self):
        with self.assertRaises(ValueError):self.fence.snapshot({'missing'})
    def test_full_snapshot_waits_for_byte_workers(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        entered=threading.Event();release=threading.Event();original=self.fence._read
        def blocked(directory,name,bound):
            if name=='asset':
                entered.set()
                if not release.wait(5):raise ValueError('Test worker release missing')
            return original(directory,name,bound)
        self.fence._read=blocked
        with ThreadPoolExecutor(max_workers=1) as executor:
            future=executor.submit(self.fence.snapshot)
            try:
                self.assertTrue(entered.wait(5));self.assertFalse(future.done())
            finally:release.set()
            self.assertIn('nested/asset',future.result(timeout=5))

    def test_identical_leaf_replacement_is_refused_with_retained_descriptors(self):
        self.fence._reuse_descriptors=True;self.fence.snapshot()
        replacement=self.root/'replacement';replacement.write_bytes(b'original');os.replace(replacement,self.asset)
        with self.assertRaisesRegex(ValueError,'leaf replaced'):self.fence.snapshot()

    def test_replacement_during_pread_is_refused(self):
        from unittest.mock import patch
        self.fence._reuse_descriptors=True;self.fence.snapshot();original=os.pread
        target=self.fence._handles[(('nested',),'asset')][0]
        def swapping(fd,size,offset):
            data=original(fd,size,offset)
            if fd==target:
                replacement=self.root/'replacement';replacement.write_bytes(b'original');os.replace(replacement,self.asset)
            return data
        with patch('pinned_package_fence.os.pread',side_effect=swapping):
            with self.assertRaisesRegex(ValueError,'leaf replaced'):self.fence.snapshot()

    def test_small_descriptor_budget_falls_back_without_changing_limits(self):
        from unittest.mock import patch
        import resource
        with patch('pinned_package_fence.resource.getrlimit',return_value=(256,1024)):
            with patch('resource.setrlimit') as set_limit:
                other=PinnedPackageFence(self.root)
                try:
                    self.assertFalse(other._reuse_descriptors);self.assertFalse(other._handles)
                    self.assertEqual(other.snapshot(),self.fence.snapshot())
                    set_limit.assert_not_called()
                finally:other.close()

    def test_short_pread_is_completed_and_retained_handles_close(self):
        from unittest.mock import patch
        self.fence._reuse_descriptors=True;self.fence.snapshot();original=os.pread
        fds=[fd for fd,_ in self.fence._handles.values()]
        with patch('pinned_package_fence.os.pread',side_effect=lambda fd,n,offset:original(fd,min(n,2),offset)):
            self.assertEqual(self.fence.snapshot()['nested/asset'],hashlib.sha256(b'original').hexdigest())
        self.fence.close()
        for fd in fds:
            with self.assertRaises(OSError):os.fstat(fd)

    def test_valid_pins_are_copied_and_close_is_terminal(self):
        pins=self.fence.snapshot();self.assertEqual(pins['nested/asset'],hashlib.sha256(b'original').hexdigest());pins.clear();self.assertTrue(self.fence.snapshot());self.fence.close()
        with self.assertRaises(ValueError):self.fence.snapshot()
if __name__=='__main__':unittest.main()
