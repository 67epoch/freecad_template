from dataclasses import replace
from unittest import TestCase

from cad_batch.modeling import Figure,Source,polygon
from cad_batch.workflow import Facts,Request
from cad_batch.work_queue import Candidate,Lane,route_candidates


def candidate(code):
    return Candidate(archive_group="test-folder",archive_code=code,
                     request=Request(source=Source(code,"A","synthetic","fixture"),
                                     facts=Facts(category="sheet",thickness_mm=2,bend_count=0,
                                                 three_dimensional_form=False,cut_stage="none"),
                                     figure=Figure(polygon(((0,0),(10,0),(10,20),(0,20))))),
                     geometry_evidence=("outer and thickness confirmed",))


class WorkQueueTests(TestCase):
    def test_conflict_does_not_block_clean_peer(self):
        a=replace(candidate("A"),blockers=("diameter conflict",))
        b=replace(candidate("B"),warnings=("title mass differs",))
        d=candidate("D")
        got=route_candidates((d,b,a),listed_names={"test-folder":("D.FCStd","D.FCMacro","D_轴测.png")})
        self.assertEqual([x.lane for x in got],[Lane.READY,Lane.REVIEW,Lane.EXISTING])
        self.assertEqual(got[0].reasons,("title mass differs",))
        self.assertIsNotNone(got[0].prepared)

    def test_missing_listing_partial_and_duplicate_remain_isolated(self):
        a,b,c=(candidate(j) for j in "ABC")
        r=route_candidates((a,b,c,a,replace(a,archive_group="unknown")),listed_names={"test-folder":("B.FCStd",)})
        self.assertEqual(sum(x.lane is Lane.READY for x in r),1)
        self.assertEqual(sum(x.lane is Lane.REVIEW for x in r),4)
        self.assertTrue(any("listing absent" in x.reasons[0] for x in r if x.reasons))

    def test_no_geometry_evidence(self):
        a=replace(candidate("A"),geometry_evidence=("",))
        self.assertEqual(route_candidates((a,),listed_names={"test-folder":()} )[0].lane,Lane.REVIEW)

    def test_scoped_hole_error_is_isolated_before_cad(self):
        from cad_batch.hole_evidence import HoleOccurrence, HoleView, ScopedHoleCallout
        bad = ScopedHoleCallout(drawing_code="A", revision="A", feature="mount",
                                nominal_mm=6, expected_count=1, occurrence_keys=("only",), views=(
                                    HoleView(view="main", keys_in_scope=("only",), occurrences=(
                                        HoleOccurrence(key="only", diameter_mm=5),)),
                                ))
        a = replace(candidate("A"), hole_checks=(bad,))
        b = candidate("B")
        c = replace(candidate("C"), hole_checks=(bad,))
        got=route_candidates((a,b,c),listed_names={"test-folder":()})
        self.assertEqual([r.lane for r in got],[Lane.READY,Lane.REVIEW,Lane.REVIEW])
        self.assertIn("5 mm",got[1].reasons[0])
        self.assertIn("revision",got[2].reasons[0])
