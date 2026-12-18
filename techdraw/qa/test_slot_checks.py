import math
import unittest
from drawing_gate import validate
from slot_checks import axes_status
from test_drawing_gate import fixture

def specimen(angle=0):
    d=(math.cos(angle),math.sin(angle));n=(-d[1],d[0]);m=(10.,5.)
    def p(x,y):return [m[0]+x*d[0]+y*n[0],m[1]+x*d[1]+y*n[1]]
    slot=dict(id='obround-A',view='front',end_centers=[p(-2,0),p(2,0)],radius_mm=1.5,
              major_segment=[p(-4.1,0),p(4.1,0)],minor_segment=[p(0,-2.1),p(0,2.1)])
    # Build a closed, independently sampled unit-test model boundary.
    arc1=[p(2+1.5*math.cos(-math.pi/2+k*math.pi/32),1.5*math.sin(-math.pi/2+k*math.pi/32)) for k in range(33)]
    arc2=[p(-2+1.5*math.cos(math.pi/2+k*math.pi/32),1.5*math.sin(math.pi/2+k*math.pi/32)) for k in range(33)]
    shape=arc1+arc2;shape.append(shape[0])
    return slot,shape

def generic_fixture(angle=0):
    x=fixture();v=x['sheets'][0]['views'][0];slot,poly=specimen(angle)
    v['holes']=[];v['slots']=[slot];v['outline'].extend([a,b] for a,b in zip(poly,poly[1:]))
    v['centerlines'].extend(dict(segment=slot[field+'_segment'],layer='GEOM-CENTER',style='CENTER',roles=['slot-'+field]) for field in ('major','minor'))
    v['symmetry']=[];v['symmetry_exclusion_reason']='此测试只检查局部槽'
    return x,v,slot

class SlotRegression(unittest.TestCase):
    def test_horizontal_vertical_rotated_all_pass(self):
        for ang in (0,math.pi/2,.71):
            x,v,s=generic_fixture(ang);self.assertEqual(validate(x),[])
    def test_swapped_roles_do_not_pass(self):
        _,_,s=generic_fixture();self.assertEqual(axes_status(s,s['minor_segment'],s['major_segment']),(False,False))
    def test_missing_minor_is_not_a_round_hole(self):
        x,v,s=generic_fixture();v['centerlines'].pop();self.assertIn('QA074',[e['code'] for e in validate(x)])
    def test_minor_through_arc_end_is_wrong(self):
        x,v,s=generic_fixture();v['centerlines'][-1]['segment']=[[8,2],[8,8]];self.assertIn('QA074',[e['code'] for e in validate(x)])
    def test_major_must_pass_beyond_end_arcs(self):
        x,v,s=generic_fixture();v['centerlines'][-2]['segment']=s['end_centers'];self.assertIn('QA073',[e['code'] for e in validate(x)])
    def test_diagonal_short_axis_not_sheet_vertical(self):
        x,v,s=generic_fixture(.71);v['centerlines'][-1]['segment']=[[10,1],[10,9]];self.assertIn('QA074',[e['code'] for e in validate(x)])
    def test_rectangle_not_a_straight_obround(self):
        x,v,s=generic_fixture();v['outline']=v['outline'][:4]+[[[6.5,3.5],[13.5,3.5]],[[13.5,3.5],[13.5,6.5]],[[13.5,6.5],[6.5,6.5]],[[6.5,6.5],[6.5,3.5]]]
        self.assertIn('QA072',[e['code'] for e in validate(x)])
    def test_slot_end_centers_not_hole_row(self):
        x,v,s=generic_fixture();v['holes']=list(map(lambda t:{'xy':t},s['end_centers']));self.assertIn('QA075',[e['code'] for e in validate(x)])
    def test_shared_line_with_part_symmetry_preserves_slot_role(self):
        x,v,s=generic_fixture();v['centerlines'][-1]['roles'].append('symmetry')
        self.assertEqual(validate(x),[])
    def test_obround_requires_distinct_end_centers(self):
        x,v,s=generic_fixture();s['end_centers'][1]=s['end_centers'][0]
        with self.assertRaises(ValueError):validate(x)
    def test_two_obrounds_use_two_midpoints_for_pattern(self):
        x,v,s=generic_fixture(math.pi/2);s2,poly=specimen(math.pi/2)
        for q in s2['end_centers']+s2['major_segment']+s2['minor_segment']:q[0]+=8
        for q in poly[:-1]:q[0]+=8
        s2['id']='obround-B';v['slots'].append(s2)
        v['outline']=[*v['outline'],*([a,b] for a,b in zip(poly,poly[1:]))]
        v['centerlines'].extend(dict(segment=s2[field+'_segment'],layer='GEOM-CENTER',style='CENTER',roles=['slot-'+field]) for field in ('major','minor'))
        # Existing x=4..16 horizontal line does not reach the new slot center x=18.
        self.assertIn('QA031',[e['code'] for e in validate(x)])
        v['centerlines'].append(dict(segment=[[9,5],[19,5]],layer='GEOM-CENTER',style='CENTER',roles=['hole-row']))
        self.assertEqual(validate(x),[])

if __name__=='__main__':unittest.main()
