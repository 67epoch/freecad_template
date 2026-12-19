import unittest

from cad_batch.modeling import Circle, Figure, Source, polygon
from cad_batch.workflow import Facts, Family, Hold, Ready, Request, classify, prepare

SOURCE = Source("DEMO", "A", "synthetic drawing", "synthetic material")
OUTER = polygon(((0, 0), (60, 0), (60, 30), (0, 30)))


def request(**changes):
    values = dict(category="sheet", thickness_mm=2, bend_count=0,
                  three_dimensional_form=False, cut_stage="none")
    return Request(source=SOURCE, facts=Facts(**(values | changes)), figure=Figure(OUTER))


class WorkflowTests(unittest.TestCase):
    def test_simple_blank(self):
        ready = prepare(request())
        self.assertIsInstance(ready, Ready)
        self.assertEqual(ready.family, Family.FLAT_BLANK)
        self.assertEqual(ready.recipe.thickness, 2)

    def test_cut_checks_geometry(self):
        base = request(cut_stage="flat")
        self.assertIsInstance(prepare(base), Hold)
        cut = Request(source=SOURCE, facts=base.facts,
                      figure=Figure(OUTER, holes=(Circle((10, 10), 2),)))
        self.assertEqual(prepare(cut).family, Family.FLAT_CUT)
        self.assertIsInstance(prepare(cut), Ready)

    def test_do_not_guess(self):
        for changes in (dict(three_dimensional_form=None), dict(cut_stage="unknown"),
                        dict(cut_stage="after_form"), dict(thickness_mm=float("nan"))):
            with self.subTest(changes=changes):
                self.assertIsInstance(prepare(request(**changes)), Hold)

    def test_known_families_are_not_silently_flattened(self):
        for facts, family in (
            (request(bend_count=1).facts, Family.FOLDED),
            (request(three_dimensional_form=True).facts, Family.FORMED),
            (Facts(category="weldment"), Family.WELDMENT),
            (Facts(category="purchased"), Family.PURCHASED),
        ):
            with self.subTest(family=family):
                self.assertEqual(classify(facts).family, family)
                self.assertIsInstance(prepare(Request(source=SOURCE, facts=facts)), Hold)

    def test_repeatable_and_requires_material(self):
        part = request()
        self.assertEqual(prepare(part), prepare(part))
        missing = Request(source=Source("DEMO","A","source",""),
                          facts=part.facts, figure=part.figure)
        self.assertIsInstance(prepare(missing), Hold)



class ParallelReturnWorkflowTests(unittest.TestCase):
    def test_requires_independent_control_geometry_and_matching_facts(self):
        import math
        from dataclasses import replace
        from cad_batch.parallel_returns import DevelopmentProof, ParallelReturns

        allowance = (3 + 0.5 * 2) * math.pi / 2
        width = 60 + 2 * (12 + allowance)
        figure = Figure(polygon(((0, 0), (width, 0), (width, 40), (0, 40))))
        q = Request(source=SOURCE, figure=figure, reference_blank=figure,
                    facts=Facts(category="sheet", thickness_mm=2, bend_count=2,
                                three_dimensional_form=False, cut_stage="none",
                                fold_family="parallel_returns"),
                    development_proof=DevelopmentProof(area_mm2=width * 40,
                                                       perimeter_mm=2 * (width + 40),
                                                       closed_loops=1),
                    parallel_spec=ParallelReturns(blank_mm=(width, 40),
                                                  bend_centers_x_mm=(12 + allowance / 2, width - 12 - allowance / 2),
                                                  formed_mm=(70, 40, 17), thickness_mm=2,
                                                  inner_radius_mm=3, allowance_source="synthetic"))
        self.assertEqual(prepare(q).family, Family.PARALLEL_RETURNS)
        self.assertIsInstance(prepare(q), Ready)
        self.assertIsInstance(prepare(replace(q, reference_blank=None)), Hold)
        self.assertIsInstance(prepare(replace(q, facts=replace(q.facts, thickness_mm=3))), Hold)
        self.assertIsInstance(prepare(replace(q, facts=replace(q.facts, cut_stage="after_form"))), Hold)
