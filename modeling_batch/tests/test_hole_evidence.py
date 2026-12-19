from unittest import TestCase

from cad_batch.hole_evidence import HoleOccurrence, check_hole_callout


class HoleCalloutTests(TestCase):
    def test_count_does_not_hide_wrong_diameter(self):
        a = HoleOccurrence(key="x", diameter_mm=7)
        b = HoleOccurrence(key="y", diameter_mm=6.5)
        r = check_hole_callout(nominal_mm=7, expected_count=2, occurrences=(b,a))
        self.assertEqual(r.count_delta, 0)
        self.assertEqual(r.wrong_diameters, (b,))
        self.assertFalse(r.matches)
        self.assertTrue(check_hole_callout(nominal_mm=7, expected_count=1, occurrences=(a,)).matches)

    def test_duplicate_physically_identified_keys_rejected(self):
        a = HoleOccurrence(key="same", diameter_mm=7)
        with self.assertRaises(ValueError):
            check_hole_callout(nominal_mm=7, expected_count=2, occurrences=(a,a))
        self.assertEqual(check_hole_callout(nominal_mm=7, expected_count=2, occurrences=(a,)).count_delta, -1)


class ScopedCalloutTests(TestCase):
    @staticmethod
    def case(*views):
        from cad_batch.hole_evidence import ScopedHoleCallout
        return ScopedHoleCallout(drawing_code="A", revision="1", feature="mount",
                                 nominal_mm=6, expected_count=2, occurrence_keys=("L", "R"), views=views)

    @staticmethod
    def view(name, keys, pairs):
        from cad_batch.hole_evidence import HoleView
        return HoleView(view=name, keys_in_scope=keys,
                        occurrences=tuple(HoleOccurrence(key=k, diameter_mm=d) for k,d in pairs))

    def test_detail_cannot_mask_mixed_full_view(self):
        from cad_batch.hole_evidence import verify_scoped_holes
        main = self.view("main", ("L", "R"), (("L", 6), ("R", 5)))
        detail = self.view("detail", ("L",), (("L", 6),))
        self.assertEqual(verify_scoped_holes(self.case(detail, main)), (
            "mount/main/R: observed diameter 5 mm, callout 6 mm",
        ))

    def test_partial_views_are_not_added_to_reach_count(self):
        from cad_batch.hole_evidence import verify_scoped_holes
        views = (self.view("left", ("L",), (("L", 6),)), self.view("right", ("R",), (("R", 6),)))
        self.assertEqual(verify_scoped_holes(self.case(*views)), ("mount: no full registered source view",))

    def test_same_count_wrong_scope_remains_blocked(self):
        from cad_batch.hole_evidence import verify_scoped_holes
        main = self.view("main", ("L", "R"), (("L", 6), ("elsewhere", 6)))
        self.assertEqual(verify_scoped_holes(self.case(main)), (
            "mount/main/R: missing occurrence", "mount/main/elsewhere: unexpected occurrence",
        ))

    def test_detail_is_not_added_to_matching_full_view(self):
        from cad_batch.hole_evidence import verify_scoped_holes
        main = self.view("main", ("L", "R"), (("R", 6), ("L", 6)))
        detail = self.view("detail", ("L",), (("L", 6),))
        self.assertEqual(verify_scoped_holes(self.case(main, detail)), ())
        with self.assertRaises(ValueError):
            verify_scoped_holes(self.case(main, main))

    def test_registered_subset_cannot_redefine_note_count(self):
        from dataclasses import replace
        from cad_batch.hole_evidence import verify_scoped_holes
        with self.assertRaisesRegex(ValueError, "original callout count"):
            verify_scoped_holes(replace(self.case(), expected_count=4))
