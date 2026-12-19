from dataclasses import replace
import unittest
from cad_batch.rectangular_tube import RoundedTube

class RoundedTubeTests(unittest.TestCase):
    def test_shape_and_unsupported_inputs(self):
        req=RoundedTube(width_mm=25.,height_mm=42.,thickness_mm=2.,outer_radius_mm=4.,length_mm=45.)
        f=req.section()
        self.assertEqual((len(f.outer),len(f.cutouts),len(f.cutouts[0])),(8,1,8))
        for update in ({"outer_radius_mm":2.},{"outer_radius_mm":12.5},{"width_mm":0.},{"length_mm":float("nan")}):
            with self.subTest(update=update),self.assertRaises(ValueError):
                replace(req,**update)
