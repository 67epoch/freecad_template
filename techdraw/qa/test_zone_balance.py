import unittest
from dataclasses import replace
from layout_fallback import BlockedLayout, Candidate, Meaning, Sheet, Stage, solve_fallback
from zone_balance import Zone, ZonePolicy, ZonePreference
from dimension_policy import Placement

def mk(id,zone,x,y,stage=Stage.PREFERRED):
    return Candidate(stage,id,'linear','18','front',3.5,
        Placement(id+zone,((x,y),(x+2,y),(x+2,y+1),(x,y+1)),(),(),zone=zone),'fixture anchor')

def fixture(pinned=None,cap=4,crossing=False):
    defs=[Meaning(t,t,'18','linear','front') for t in ['A','B','C']]
    prefs=[ZonePreference(t,('RT','LT'),pinned if t=='C' else None) for t in ['A','B','C']]
    zones=(Zone('RT',(12,1,29,12),2,cap),Zone('LT',(1,1,11,12),2,4))
    policies=ZonePolicy(zones,tuple(prefs))
    choices={}
    for i,t in enumerate(['A','B','C']):
        y=3+i*3; choices[t]=[mk(t,'RT',18,y),mk(t,'LT',3,y)]
    if crossing:choices['C'][1]=mk('C','LT',11,y)
    scene=Sheet('sheet',Stage.PREFERRED,(0,0,30,30),(),choices,zone_policy=policies)
    return defs,[scene]

class LoadTests(unittest.TestCase):
    def test_preferred_upper_right_not_all_need_stay_there(self):
        rec,sc=fixture()
        out=solve_fallback(rec,sc)
        self.assertEqual(sum(v.placement.zone=='RT' for v in out.placements.values()),2)
    def test_required_upper_right_cannot_move_to_other_region(self):
        rec,sc=fixture(pinned='RT')
        out=solve_fallback(rec,sc)
        self.assertEqual(out.placements['C'].placement.zone,'RT')
    def test_capacity_hard_limit_with_all_pinned(self):
        rec,sc=fixture(pinned='RT',cap=2)
        s=sc[0];z=replace(s.zone_policy,preferences=tuple(replace(p,pinned='RT') for p in s.zone_policy.preferences))
        with self.assertRaises(BlockedLayout):solve_fallback(rec,[replace(s,zone_policy=z)])
    def test_zone_name_does_not_override_spatial_bound(self):
        rec,sc=fixture(crossing=True)
        r=solve_fallback(rec,sc)
        self.assertEqual(r.placements['C'].placement.zone,'RT')
