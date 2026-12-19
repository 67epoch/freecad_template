from unittest import TestCase

from cad_batch.handed_blank import reflect_blank_x
from cad_batch.modeling import Circle,Figure,polygon
from cad_batch.native_fold import FoldLine


class HandedBlankTests(TestCase):
    def test_only_the_authorized_axis_transforms_holes_and_fold_side(self):
        f=Figure(polygon(((0,0),(40,0),(40,20),(0,20))),(),(Circle((7,4),2),))
        b=FoldLine(name="A",ends=((14,-3),(14,23)),inner_radius_mm=2,angle_deg=90,k_ansi=.5,basis="source geometry",position="middle",move_other_side=False,reverse_normal=True)
        a, (v,) = reflect_blank_x(f,(b,),axis_x_mm=20,basis="opposite hand per source view")
        self.assertEqual(a.holes,(Circle((33,4),2),))
        self.assertEqual(v.ends,((26,23),(26,-3)))
        self.assertEqual((v.move_other_side,v.reverse_normal,v.k_ansi),(False,True,.5))
        got,_=reflect_blank_x(a,(v,),axis_x_mm=20,basis="original registration")
        self.assertEqual(got,f)

    def test_no_handed_assumption_without_explicit_authority(self):
        f=Figure(polygon(((0,0),(40,0),(40,20),(0,20))))
        with self.assertRaises(ValueError):
            reflect_blank_x(f,(),axis_x_mm=20,basis="")
