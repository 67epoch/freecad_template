from math import sqrt
from unittest import TestCase

from cad_batch.features import hole_row, obround
from cad_batch.modeling import validate_loop


class FeatureTests(TestCase):
    def test_slot_uses_arc_centers(self):
        slot = obround((3,4), (13,4), width=6)
        validate_loop(slot)
        self.assertEqual(slot[1].middle, (16,4))
        self.assertEqual(slot[3].middle, (0,4))
        self.assertEqual(slot[0].start, (3,1))

    def test_slot_rotates(self):
        slot = obround((0,0), (10,10), width=4)
        validate_loop(slot)
        self.assertAlmostEqual(slot[1].middle[0], 10+sqrt(2))
        self.assertAlmostEqual(slot[0].start[1], -sqrt(2))

    def test_invalid_slot(self):
        for args in [((0,0),(0,0),5), ((0,0),(2,1),0), ((0,0),(1,float("inf")),6)]:
            with self.assertRaises(ValueError):
                obround(*args[:2],width=args[2])

    def test_hole_row(self):
        holes = hole_row((9,20), pitch=(0,-6), count=3, diameter=4)
        self.assertEqual([x.center for x in holes], [(9,20),(9,14),(9,8)])
        self.assertTrue(all(x.radius==2 for x in holes))

    def test_invalid_holes(self):
        for count, step in [(2,(0,0)), (2,(3,0)), (2,(4,0)), (False,(8,0))]:
            with self.assertRaises(ValueError):
                hole_row((0,0), pitch=step, count=count, diameter=4)


    def test_rounded_rectangle(self):
        from cad_batch.features import rounded_rectangle
        edges=rounded_rectangle(40,80,4)
        self.assertEqual(len(edges),8)
        validate_loop(edges)
        with self.assertRaises(ValueError):
            rounded_rectangle(8,20,4)


class AnnulusTests(TestCase):
    def test_annulus_validates_both_source_dimensions(self):
        from cad_batch.features import annulus
        from cad_batch.modeling import validate_figure
        f = annulus(outer_diameter=50., inner_diameter=40.)
        validate_figure(f)
        self.assertEqual(f.outer[0].start, (25., 0.))
        self.assertEqual(f.holes[0].radius, 20.)
        for inner in (0, 50, 55, float("nan")):
            with self.assertRaises(ValueError):
                annulus(outer_diameter=50., inner_diameter=inner)


class RadialSlotsTests(TestCase):
    def test_connects_without_approximating_the_circular_lips(self):
        from math import hypot
        from cad_batch.features import radial_slotted_opening

        loop = radial_slotted_opening((5., 3.), core_radius=14., reach_radius=20.,
                                      slot_width=4., count=4)
        self.assertEqual(len(loop), 16)
        validate_loop(loop)
        self.assertAlmostEqual(hypot(loop[0].middle[0]-5, loop[0].middle[1]-3), 20)
        self.assertAlmostEqual(loop[0].end[1]-loop[0].start[1], 4)
        inset = radial_slotted_opening((0.,0.), core_radius=14., reach_radius=20.,
                                        slot_width=4., count=4, kind="inward_tabs")
        validate_loop(inset)
        self.assertEqual(inset[0].middle,(14.,0.))
        self.assertAlmostEqual(hypot(*inset[2].middle),20.)
        with self.assertRaises(ValueError):
            radial_slotted_opening((0.,0.), core_radius=14., reach_radius=20.,
                                   slot_width=24., count=4)
