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
