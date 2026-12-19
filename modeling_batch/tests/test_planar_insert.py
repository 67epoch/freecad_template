import math
import unittest

from cad_batch.planar_insert import PlanarInsert


class PlanarInsertTests(unittest.TestCase):
    def test_nonzero_base_before_rotation(self):
        transform = PlanarInsert.from_insert(
            insertion=(10, 20), base=(3, 4), scales=(2, 2, 1), rotation=math.pi / 2,
        )
        self.assertEqual(transform.point((3, 4)), (10, 20))
        x, y = transform.point((4, 4))
        self.assertAlmostEqual(x, 10)
        self.assertAlmostEqual(y, 22)
        self.assertEqual(transform.length(2.75), 5.5)
        a, b = transform.arc_angles(5 * math.pi / 3, 7 * math.pi / 3)
        self.assertAlmostEqual(b - a, 2 * math.pi / 3)

    def test_nested_order(self):
        inner = PlanarInsert.from_insert(insertion=(4, 5), base=(0, 1), scales=(3, 3, 3))
        outer = PlanarInsert.from_insert(insertion=(10, 20), base=(4, 5), rotation=math.pi / 2)
        p = (1, 2, 0)
        actual = outer.compose(inner).point(p)
        expected = outer.point(inner.point(p))
        for x, y in zip(actual, expected, strict=True):
            self.assertAlmostEqual(x, y)
        self.assertAlmostEqual(outer.compose(inner).length(1), 3)

    def test_unsupported_operations_stop(self):
        for args in [
            {"scales": (1, 2, 1)}, {"scales": (-1, -1, 1)},
            {"scales": (0, 0, 1)}, {"normal": (0, 0, -1)},
            {"columns": 2}, {"insertion": (0, 0, 1)},
            {"rotation": math.nan},
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                PlanarInsert.from_insert(**({"base": (0, 0), "insertion": (0, 0)} | args))
        with self.assertRaises(ValueError):
            PlanarInsert().point((0, 0, 5))
        with self.assertRaises(ValueError):
            PlanarInsert().length(-1)
