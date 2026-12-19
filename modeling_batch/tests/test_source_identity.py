from dataclasses import replace
from unittest import TestCase
from cad_batch.source_identity import DrawingSource

class TestCacheIdentity(TestCase):
    one=DrawingSource(vehicle='T-X',drawing_code='00012345',asset_id='asset0',sha256='a'*64)
    def test_part_codes_across_vehicles_do_not_alias(self):
        self.assertNotEqual(self.one.cache_key,replace(self.one,vehicle='T-Y').cache_key)
    def test_revisions_cannot_overwrite(self):
        for changes in [{'asset_id':'asset1'},{'sha256':'b'*64}]:
            self.assertNotEqual(self.one.cache_key,replace(self.one,**changes).cache_key)
    def test_reject_path_and_unverified_digest(self):
        for changes in [{'drawing_code':'../../x'},{'asset_id':'x/y'},{'vehicle':''},{'sha256':'pending'}]:
            with self.assertRaises(ValueError):replace(self.one,**changes)
