from dataclasses import replace
from unittest import TestCase

from cad_batch.dimension_evidence import Evidence,NumericBasis,Requirement,verify_dimensions
from cad_batch.work_queue import Lane,route_candidates
from test_work_queue import candidate


class OwnershipTests(TestCase):
    def setUp(self):
        scope=dict(field="web_width_mm",drawing_code="A",revision="A",view="section",
                   feature="inner_web")
        self.req=Requirement(**scope,value_mm=33,endpoints=((3,5),(36,5)),direction=(1,0))
        self.proof=Evidence(**scope,dimension_id="linear_1",value_mm=33,
                            witnesses=((36,5),(3,5)),direction=(-1,0),basis=NumericBasis.GEOMETRY)

    def test_text_placement_cannot_assign_ownership(self):
        # The label can be positioned anywhere; only actual witness origins are read.
        source={"text_anchor": (200,200), "witnesses": self.proof.witnesses}
        got=lambda x: verify_dimensions((self.req,), (replace(self.proof,witnesses=x["witnesses"]),))
        self.assertEqual(got(source),())
        self.assertEqual(got({**source,"text_anchor": (2,4)}),())

    def test_adjacent_positive_number_held_even_with_same_field_tag(self):
        wrong=replace(self.proof,dimension_id="linear_2",witnesses=((0,0),(41,0)),value_mm=41)
        self.assertIn("witnesses",verify_dimensions((self.req,),(wrong,))[0])
        a=replace(candidate("A"),dimension_requirements=(self.req,),dimension_proof=(wrong,))
        got=route_candidates((a,candidate("B")),listed_names={"test-folder": ()})
        self.assertEqual([(q.candidate.archive_code,q.lane) for q in got],[("B",Lane.READY),("A",Lane.REVIEW)])

    def test_revision_missing_records_and_override(self):
        self.assertIn("revision",verify_dimensions((self.req,),(replace(self.proof,revision="B"),))[0])
        self.assertTrue(verify_dimensions((self.req,),()))
        self.assertTrue(verify_dimensions((self.req,),(replace(self.proof,basis=NumericBasis.OVERRIDE),)))

    def test_value_is_checked_even_with_valid_witnesses(self):
        wrong=replace(self.proof,value_mm=34)
        self.assertIn("disagree",verify_dimensions((self.req,),(wrong,))[0])

    def test_documented_rounding_and_measurement_direction(self):
        req=replace(self.req,endpoints=((3,5),(36.03,5)),nominal_tolerance_mm=.05)
        evidence=replace(self.proof,witnesses=req.endpoints,basis=NumericBasis.NOMINAL)
        self.assertEqual(verify_dimensions((req,),(evidence,)),())
        self.assertTrue(verify_dimensions((req,),(replace(evidence,basis=NumericBasis.GEOMETRY),)))
        self.assertIn("direction",verify_dimensions((req,),(replace(evidence,direction=(0,1)),))[0])
