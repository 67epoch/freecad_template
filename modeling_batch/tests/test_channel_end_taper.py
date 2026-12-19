import unittest
from dataclasses import replace
from cad_batch.channel_end_taper import PairedEndTaper

class EndTaperTests(unittest.TestCase):
    def test_bounds(self):
        spec=PairedEndTaper(length_mm=18.,end_height_mm=19.,straight_flange_start_mm=8.,thickness_mm=3.)
        spec.validate(flange_height_mm=32.,seam_mm=60.)
        for change in ({"length_mm":60.},{"length_mm":float("nan")},{"end_height_mm":8.},
                       {"end_height_mm":32.},{"thickness_mm":8.},{"end":"middle"}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                replace(spec,**change).validate(flange_height_mm=32.,seam_mm=60.)
