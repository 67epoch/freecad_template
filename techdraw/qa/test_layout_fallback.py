import unittest
from dataclasses import replace

from dimension_policy import Placement
from layout_fallback import BlockedLayout, Candidate, Contact, Keepout, Meaning, Sheet, Stage, solve_fallback

def box(x,y,w=2,h=1):return ((x,y),(x+w,y),(x+w,y+h),(x,y+h))
def c(name,x,y,stage=Stage.PREFERRED,**extra):
    cfg=dict(stage=stage,feature_id='hole-a',role='diameter',text='⌀18',view='main',font_mm=3.5,
             placement=Placement(name,box(x,y),(),(),0.),anchor_proof='projection/main/circle-1')
    cfg.update(extra)
    return Candidate(**cfg)

m=Meaning('d1','hole-a','⌀18','diameter','main')

def s(*cands,obstacles=(),**extra):
    cfg=dict(id='a4/base',stage=Stage.PREFERRED,frame=(0,0,30,30),keepouts=obstacles,candidates={'d1':cands})
    cfg.update(extra)
    return Sheet(**cfg)

class Fallback(unittest.TestCase):
    def test_preferred_wins_even_if_remote_candidate_cheaper(self):
        a=c('first',3,4); a=replace(a,placement=replace(a.placement,penalty=100.))
        r=solve_fallback([m],[s(a,c('later',6,8,Stage.SAME_SIDE_NEW_LANE))])
        self.assertEqual(r.placements['d1'].placement.name,'first')
    def test_local_lane_only_after_preferred_blocked(self):
        frame=Keepout('title','title_block',polygon=box(2,2,6,6))
        r=solve_fallback([m],[s(c('first',3,4),c('outer lane',12,7,Stage.SAME_SIDE_NEW_LANE),obstacles=(frame,))])
        self.assertEqual(r.stage,Stage.SAME_SIDE_NEW_LANE)
        self.assertTrue(r.attempts)
    def test_existing_view_used_only_at_right_stage(self):
        r=solve_fallback([m],[s(c('false',4,4,view='side'),c('side',8,8,Stage.ANOTHER_EXISTING_VIEW,view='side'))])
        self.assertEqual(r.stage,Stage.ANOTHER_EXISTING_VIEW)
    def test_reflow_needs_separate_regenerated_sheet(self):
        candidate=c('moved',4,4,Stage.REFLOW_VIEWS)
        with self.assertRaises(BlockedLayout):solve_fallback([m],[s(candidate)])
        r=solve_fallback([m],[s(candidate,stage=Stage.REFLOW_VIEWS,rebuild_proof='projection regenerated')])
        self.assertEqual(r.stage,Stage.REFLOW_VIEWS)
    def test_sheet_format_can_never_change_silently(self):
        a=s(c('larger',4,4,Stage.APPROVED_LARGER_SHEET),stage=Stage.APPROVED_LARGER_SHEET,
            sheet_format='A3',rebuild_proof='templates/A3')
        with self.assertRaises(BlockedLayout):solve_fallback([m],[a])
        self.assertEqual(solve_fallback([m],[a],approved_formats=('A4','A3')).stage,Stage.APPROVED_LARGER_SHEET)
    def test_does_not_shrink_font_change_value_or_drop_dimension(self):
        with self.assertRaises(BlockedLayout):
            solve_fallback([m],[s(c('shrunken',4,4,font_mm=2.5),c('changed',6,7,text='⌀16'))])
        missing=s(c('normal',4,4),candidates={})
        with self.assertRaises(ValueError):solve_fallback([m],[missing])
    def test_own_outline_takes_a_verified_anchor_only(self):
        o=Keepout('edge','own_outline',view='main',line=((5,2),(5,8)))
        p=Placement('attached',box(13,4),(((5,4),(11,4)),),(((5,4),(6,3.7),(6,4.3)),))
        base=c('attached',1,1,placement=p,line_roles=('leader',))
        with self.assertRaises(BlockedLayout):solve_fallback([m],[s(base,obstacles=(o,))])
        t=(Contact('edge','segment',0,(5,4),'anchor','same CAD edge'),
           Contact('edge','arrow',0,(5,4),'anchor','same CAD edge'))
        solve_fallback([m],[s(replace(base,contacts=t),obstacles=(o,))])
    def test_same_whitelist_does_not_override_other_view(self):
        o=Keepout('foreign','own_outline',view='side',line=((5,2),(5,8)))
        p=Placement('leader',box(13,4),(((5,4),(11,4)),),())
        a=c('leader',4,4,placement=p,line_roles=('leader',),contacts=(Contact('foreign','segment',0,(5,4),'anchor','wrong view'),))
        with self.assertRaises(BlockedLayout):solve_fallback([m],[s(a,obstacles=(o,))])
    def test_verified_crossing_is_only_for_witness(self):
        o=Keepout('cross','own_outline',view='main',line=((7,2),(7,8)))
        p=Placement('candidate',box(13,4),(((5,4),(11,4)),),())
        t=(Contact('cross','segment',0,kind='projection_witness',proof='same view projection of actual hole'),)
        a=c('candidate',4,4,placement=p,line_roles=('witness',),contacts=t)
        solve_fallback([m],[s(a,obstacles=(o,))])
        with self.assertRaises(BlockedLayout):solve_fallback([m],[s(replace(a,line_roles=('leader',)),obstacles=(o,))])
    def test_overall_rail_stays_outside_nested_local_rail(self):
        local=replace(m,id='d2',feature_id='slot-a')
        near=c('overall too close',5,5,rail=('H+',0,20,2.,'overall'))
        far=c('overall out',9,15,Stage.SAME_SIDE_NEW_LANE,rail=('H+',0,20,9.,'overall'))
        small=c('small',5,10,feature_id='slot-a',rail=('H+',2,8,6.,'local'))
        r=solve_fallback([m,local],[s(candidates={'d1':[near,far],'d2':[small]})])
        self.assertEqual(r.placements['d1'].placement.name,'overall out')
    def test_budget_stop_does_not_claim_infeasible_or_jump_tiers(self):
        a=s(c('preferred',5,5),c('fallback',15,15,Stage.ANOTHER_SIDE_SAME_VIEW))
        with self.assertRaisesRegex(BlockedLayout,'budget'):solve_fallback([m],[a],node_limit=1)
    def test_hard_clearance_cannot_be_reduced(self):
        with self.assertRaises(ValueError):solve_fallback([m],[s(c('first',3,4))],clearance_mm=.1)

if __name__=='__main__':unittest.main()
