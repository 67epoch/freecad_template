import unittest
from cad_batch.bend_preflight import BendSliceReport


class BendSliceTests(unittest.TestCase):
    def report(self, **changes):
        fields = dict(nominal_pieces=2, deep_probe_pieces=2, support_edges=1,
                      section_depth_mm=1.5, thickness_mm=1.5)
        return BendSliceReport(**(fields | changes))

    def test_partition(self):
        self.assertEqual(self.report().status, "partitioned")

    def test_probe_can_explain_but_cannot_pass_a_bridge(self):
        self.assertEqual(self.report(nominal_pieces=1, section_depth_mm=1.71).status,
                         "corner_bridge")
        self.assertEqual(self.report(nominal_pieces=1, section_depth_mm=1.5).status,
                         "no_partition")

    def test_require_single_support(self):
        self.assertEqual(self.report(support_edges=2).status, "disconnected_support")

    def test_invalid_inputs(self):
        for change in ({"thickness_mm":0.}, {"section_depth_mm":float("nan")}, {"deep_probe_pieces":True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.report(**change).status


if __name__ == "__main__":
    unittest.main()
