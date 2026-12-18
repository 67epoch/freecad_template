import unittest
from visual_clearance import line_gap, poly_gap, rotate_box, stroke_shapes
from slot_checks import quantity_ok
import xml.etree.ElementTree as ET

class Clearances(unittest.TestCase):
    def test_line_through_actual_ink(self):
        self.assertEqual(line_gap((0,1),(4,1),rotate_box((1,0,2,2),None)),0)
    def test_parallel_line_close_even_without_crossing(self):
        self.assertAlmostEqual(line_gap((0,2.09),(4,2.09),rotate_box((1,0,2,2),None)),.09)
    def test_distant_line_outside_letters(self):
        self.assertGreater(line_gap((0,3),(4,3),rotate_box((1,0,2,2),None)),.32)
    def test_angle_uses_oriented_extent_not_enlarged_axis_bbox(self):
        p=rotate_box((0,0,4,1),'rotate(45 0 0)')
        self.assertGreater(line_gap((0,2),(0,2.8),p),.32)
    def test_rotated_ink_intersection(self):
        p=rotate_box((0,0,4,1),'rotate(45 0 0)')
        self.assertEqual(line_gap((1.2,1.2),(1.7,1.4),p),0)
    def test_letter_rect_against_other_rotated_label(self):
        p=rotate_box((0,0,4,1),'rotate(45 0 0)')
        self.assertEqual(poly_gap(p,rotate_box((1,1,1,1),'rotate(10 1 1)')),0)
    def test_ink_on_arrowhead_polygon(self):
        a=rotate_box((0,0,2,2),None)
        self.assertEqual(poly_gap(a,[(1,1),(4,0),(4,1)]),0)
    def test_unsupported_transform_fails_closed(self):
        with self.assertRaises(ValueError):rotate_box((0,0,1,1),'scale(2)')
    def test_svg_arrow_is_solid_polygon(self):
        e=ET.fromstring('<polygon points="0,0 3,0 3,1"/>')
        self.assertEqual(next(stroke_shapes(e))[0],'polygon')
    def test_shared_slots_must_show_two_places(self):
        self.assertTrue(quantity_ok(['2处'],2))
        self.assertTrue(quantity_ok(['2 处'],2))
        self.assertFalse(quantity_ok([],2))
        self.assertFalse(quantity_ok(['4处'],2))
        self.assertFalse(quantity_ok(['2处','2处'],2))
        self.assertFalse(quantity_ok(['4×R'],2))

if __name__=='__main__':unittest.main()
