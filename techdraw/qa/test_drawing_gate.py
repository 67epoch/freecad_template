import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from drawing_gate import validate

def fixture():
    return dict(schema='techdraw-audit/v1',sheets=[dict(id='SYNTHETIC-01',views=[dict(id='front',
        outline=[[[0,0],[20,0]],[[20,0],[20,10]],[[20,10],[0,10]],[[0,10],[0,0]]],
        slots=[],slots_exclusion_reason='圆孔试件，无槽',
        holes=[dict(xy=[5,5]),dict(xy=[15,5])],
        symmetry=[dict(axis='V',at_mm=10,extent_mm=[0,10])],
        centerlines=[dict(segment=s,layer='GEOM-CENTER',style='CENTER')
                     for s in ([[4,5],[16,5]],[[10,-1],[10,11]])],
        features=[dict(physical_id=i,group='edge-treatment',kind='C',value_mm=1)
                  for i in ('left-top','right-top')],
        dimensions=[dict(id='height',anchors=[[20,0],[20,10]],
                         segments=[[[20,0],[24,0]],[[20,10],[24,10]],[[24,0],[24,10]]],label='10'),
                    dict(id='chamfer',anchors=[[0,0]],segments=[[[0,0],[-4,-4]],[[-4,-4],[-8,-4]]],
                         label='2×C1',feature_group='edge-treatment')])])])

class GateRegression(unittest.TestCase):
    def setUp(self):
        self.x=fixture()
        self.v=self.x['sheets'][0]['views'][0]
    def fails(self, key):
        self.assertIn(key,[x['code'] for x in validate(self.x)])
    def test_fixture_passes(self):self.assertEqual(validate(self.x),[])
    def test_floating_witness_fails(self):
        self.v['dimensions'][0]['anchors'][0]=[19,.7]
        self.fails('QA011')
    def test_missing_anchor_evidence_fails(self):
        self.v['dimensions'][0]['anchors']=[]
        self.fails('QA010')
    def test_crossing_groups_fail(self):
        self.v['dimensions'][1]['segments'].append([[22,5],[26,5]])
        self.fails('QA021')
    def test_shared_endpoint_is_not_a_crossing(self):
        self.v['dimensions'][1]['segments'].append([[20,-2],[20,0]])
        self.assertEqual(validate(self.x),[])
    def test_holes_without_row_fail(self):
        self.v['centerlines'].pop(0)
        self.fails('QA031')
    def test_two_small_crosses_not_a_continuous_row(self):
        self.v['centerlines'][0]['segment']=[[4,5],[6,5]]
        self.v['centerlines'].append(dict(segment=[[14,5],[16,5]],layer='GEOM-CENTER',style='CENTER'))
        self.fails('QA031')
    def test_centerline_wrong_style(self):
        self.v['centerlines'][0]['style']='CONTINUOUS'
        self.fails('QA030')
    def test_centerline_wrong_layer(self):
        self.v['centerlines'][0]['layer']='DIMENSIONS'
        self.fails('QA030')
    def test_offset_symmetry(self):
        self.v['centerlines'][1]['segment']=[[11,-1],[11,11]]
        self.fails('QA041')
    def test_unreviewed_symmetry(self):
        self.v['symmetry']=[]
        self.fails('QA040')
    def test_asymmetric_holes_not_treated_as_symmetric(self):
        self.v['holes'][1]['xy']=[13,5]
        self.fails('QA044')
    def test_repeat_without_multiplier(self):
        self.v['dimensions'][1]['label']='C1'
        self.fails('QA053')
    def test_wrong_size(self):
        self.v['dimensions'][1]['label']='2×C2'
        self.fails('QA053')
    def test_mixed_radius_chamfer(self):
        self.v['features'][1]['kind']='R'
        self.fails('QA051')
    def test_duplicate_physical_feature_in_other_projection(self):
        other=copy.deepcopy(self.v);other['id']='auxiliary'
        other['dimensions']=[]  # same geometry in another projection, not a new feature.
        self.x['sheets'][0]['views'].append(other)
        self.assertEqual(validate(self.x),[])
    def test_physical_feature_cannot_be_in_two_groups(self):
        other=copy.deepcopy(self.v['features'][0]);other['group']='other treatment'
        self.v['features'].append(other)
        self.fails('QA056')
    def test_changed_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            a=dict()
            for ext in ('svg','pdf','fcstd'):
                path=Path(d)/('test.'+ext);path.write_bytes(b'test')
                a[ext]=dict(path=path.name,sha256=hashlib.sha256(b'test').hexdigest())
            self.x['sheets'][0]['artifacts']=a
            self.assertEqual(validate(self.x,d),[])
            (Path(d)/'test.svg').write_bytes(b'other')
            self.assertIn('QA002',[r['code'] for r in validate(self.x,d)])

if __name__=='__main__':unittest.main()
