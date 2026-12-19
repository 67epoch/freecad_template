from dataclasses import replace
from unittest import TestCase

from cad_batch.modeling import Source
from cad_batch.straight_flange_pair import Flange, StraightFlangePair


class FlangePairTests(TestCase):
    def test_reject_nonfinite_or_unphysical_flange(self):
        for r, l in ((0, 20), (-1, 20), (2, float("nan")), (float("inf"), 20)):
            with self.subTest(r=r, l=l), self.assertRaises(ValueError):
                Flange(radius_mm=r, straight_mm=l)

    def test_explicit_direction_and_web(self):
        with self.assertRaises(ValueError):
            Flange(radius_mm=2, straight_mm=12, inverted="false")
        src = Source("SYN", "A", "synthetic drawing", "aluminum")
        leg = Flange(radius_mm=2, straight_mm=12)
        good = StraightFlangePair(source=src, straight_web_mm=14, seam_mm=64, thickness_mm=2,
                                  left=leg, right=leg)
        for key in ("straight_web_mm", "seam_mm", "thickness_mm"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                replace(good, **{key: 0})
