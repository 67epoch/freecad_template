from dataclasses import replace
from unittest import TestCase
from cad_batch.stock_projection import StockView, verify_square_end_stock as verify

class TestStockView(TestCase):
    v=StockView(witness="view A: 4 observed segments",axis_sides=(((0,0),(30,40)),((22,46),(-8,6))),
                end_edges=(((-8,6),(0,0)),((30,40),(22,46))))
    def check(self,v):return verify(v,length_mm=50,width_mm=10)
    def test_rotated_and_reverse_edges_pass(self):
        self.assertEqual(self.check(self.v),())
        self.assertEqual(self.check(replace(self.v,end_edges=self.v.end_edges[::-1])),())
    def test_end_shear_holds_even_with_exact_length(self):
        v=replace(self.v,axis_sides=(((0,0),(30,40)),((26,49),(-4,9))))
        self.assertTrue(self.check(v))
    def test_wrong_independent_end_holds(self):
        v=replace(self.v,end_edges=(self.v.end_edges[0],self.v.end_edges[0]))
        self.assertIn("two observed closing end edges are not aligned",self.check(v))
    def test_machining_witness_holds(self):
        self.assertTrue(self.check(replace(self.v,other_feature_witnesses=("side opening",))))
    def test_must_not_use_tolerance_to_force_match(self):
        with self.assertRaises(ValueError):
            verify(self.v,length_mm=50,width_mm=10,numerical_tol_mm=1)
