import unittest
from dataclasses import replace
from gb_slot_profile import EndSlot, check_group

class Fig30(unittest.TestCase):
    def setUp(self):
        self.a=EndSlot('A',((0,0),(6,0)),(4.,4.),True,True)
        self.b=replace(self.a,feature_id='B')
        self.inputs=dict(representative='A',overall_label='14',width_label='8',radius_label='R',
                         quantity_label='2个相同长圆孔',quantity_target='A')
    def test_fig30_derived_bare_radius_and_unambiguous_multiplicity(self):
        self.assertEqual(check_group([self.a,self.b],**self.inputs),[])
    def test_no_redundant_numeric_derived_radius(self):
        self.inputs['radius_label']='R4'
        self.assertTrue(any(x.startswith('GBS07') for x in check_group([self.a,self.b],**self.inputs)))
    def test_unattached_quantity_rejected(self):
        self.inputs['quantity_target']=None
        self.assertTrue(any(x.startswith('GBS06') for x in check_group([self.a,self.b],**self.inputs)))
    def test_radius_count_is_not_slot_count(self):
        self.inputs['quantity_label']='4×R'
        self.assertTrue(any(x.startswith('GBS06') for x in check_group([self.a,self.b],**self.inputs)))
    def test_center_distance_is_not_overall_length(self):
        self.inputs['overall_label']='6'
        self.assertTrue(any(x.startswith('GBS03') for x in check_group([self.a,self.b],**self.inputs)))
    def test_open_slot_does_not_inherit_bare_R(self):
        self.b=replace(self.b,two_semicircle_ends=False)
        self.assertTrue(any(x.startswith('GBS08') for x in check_group([self.a,self.b],**self.inputs)))
    def test_different_slots_cannot_share_one_dimension_group(self):
        self.b=replace(self.b,cap_radius_mm=(5.,5.))
        self.assertTrue(any(x.startswith('GBS05') for x in check_group([self.a,self.b],**self.inputs)))
