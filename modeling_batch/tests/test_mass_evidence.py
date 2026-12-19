import unittest
from cad_batch.mass_evidence import MassCheck as C, MassInterval as I, compare_single_piece_mass as check


class MassEvidenceTests(unittest.TestCase):
    def test_proven_lower_bound_detects_impossible_small_mass(self):
        self.assertEqual(check(I(lower_kg="0.032"), "0.02", rounding_step_kg="0.01"), C.CONFLICT)

    def test_proven_upper_bound_detects_impossible_large_mass(self):
        self.assertEqual(check(I(upper_kg="1.44"), "1.5", rounding_step_kg="0.1"), C.CONFLICT)

    def test_boundary_is_not_conflict(self):
        self.assertEqual(check(I(upper_kg="1.45"), "1.5", rounding_step_kg="0.1"), C.COMPATIBLE)

    def test_unknown_other_bound_does_not_invent_conflict(self):
        self.assertEqual(check(I(lower_kg="0.02"), "0.11", rounding_step_kg="0.01"), C.COMPATIBLE)

    def test_invalid_values_are_rejected(self):
        for lo, hi in ((None,None),("nan",None),("1","0.5"),(None,"0")):
            with self.subTest(lo=lo,hi=hi), self.assertRaises(ValueError):
                I(lo,hi)
        with self.assertRaises(ValueError):
            check(I(upper_kg="1"),"1",rounding_step_kg="0")
