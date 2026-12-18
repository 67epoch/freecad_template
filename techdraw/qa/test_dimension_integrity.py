from dataclasses import replace
import unittest
from dimension_integrity import DimensionRecord, lint

a=DimensionRecord('a','slot','length','main','source_drawing','drawing rev/page/anchor','23',23,axis='X',datum_pair=('x0','x1'))
class Integrity(unittest.TestCase):
    def test_valid_physical_dimension(self):self.assertEqual(lint([a]),[])
    def test_guessed_values_cannot_be_published(self):
        self.assertIn('DIM03',[x['code'] for x in lint([replace(a,source='guessed_model')])])
    def test_verified_derived_reference_is_parenthesized(self):
        self.assertEqual(lint([replace(a,source='derived_verified',reference_only=True,text='(23)')]),[])
        self.assertIn('DIM05',[x['code'] for x in lint([replace(a,source='derived_verified',reference_only=True)])])
    def test_duplicate_control_across_views(self):
        self.assertIn('DIM08',[x['code'] for x in lint([a,replace(a,id='b',view='other')])])
    def test_closed_linear_chain_requires_reference(self):
        b=replace(a,id='b',feature_id='inner',datum_pair=('x1','x2')); c=replace(a,id='c',feature_id='outer',datum_pair=('x0','x2'))
        self.assertIn('DIM10',[x['code'] for x in lint([a,b,c])])
        self.assertEqual(lint([a,b,replace(c,reference_only=True,text='(46)',model_mm=46.,source='derived_verified')]),[])
    def test_tolerance_defect(self):
        self.assertIn('DIM06',[x['code'] for x in lint([replace(a,tolerance=(.5,-.5))])])
    def test_wrong_projection_cannot_autodimension(self):
        self.assertIn('DIM04',[x['code'] for x in lint([replace(a,true_size=False)])])
