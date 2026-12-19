import unittest
from cad_batch.local_a2plus import LocalPlacement

class LocalPlacementTests(unittest.TestCase):
    def test_axis_swap_pure_rotation(self):
        p = LocalPlacement(x_axis=(0.,1.,0.), y_axis=(1.,0.,0.), origin=(2.,3.,4.))
        self.assertEqual(p.origin, (2.,3.,4.))

    def test_scaled_or_nonorthogonal_axes_are_rejected(self):
        for x,y in (((2.,0.,0.),(0.,1.,0.)), ((1.,0.,0.),(1.,0.,0.))):
            with self.subTest(x=x,y=y), self.assertRaises(ValueError):
                LocalPlacement(x_axis=x,y_axis=y,origin=(0.,0.,0.))

    def test_bad_origin_is_rejected(self):
        for t in ((0.,1.),(0.,1.,float("nan"))):
            with self.subTest(origin=t),self.assertRaises(ValueError):
                LocalPlacement(x_axis=(1.,0.,0.),y_axis=(0.,1.,0.),origin=t)

if __name__ == '__main__':
    unittest.main()
