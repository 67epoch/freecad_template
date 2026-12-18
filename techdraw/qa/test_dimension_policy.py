import unittest
from dimension_policy import plan_feature, dimensions_to_emit, Placement, Obstacle, NoPlacement, reserve_placement_groups

def b(x,y,w=2,h=1):return ((x,y),(x+w,y),(x+w,y+h),(x,y+h))
def p(name,x,y,price=0,leaders=(),arrows=()):return Placement(name,b(x,y),leaders,arrows,price)

class SemanticRules(unittest.TestCase):
    def test_45_degree_chamfer_c_prefix(self):self.assertEqual(plan_feature('chamfer',angle_deg=45,leg=1,count=2)[0].text,'2×C1')
    def test_non45_chamfer_is_leg_and_angle(self):
        self.assertEqual([d.text for d in plan_feature('chamfer',angle_deg=30,leg=2)],['2','30°'])
    def test_fillet_and_circle_have_different_symbols_and_targets(self):
        self.assertEqual(plan_feature('fillet',radius=3,count=4)[0].text,'4×R3')
        self.assertEqual(plan_feature('diameter',diameter=18)[0].anchor_kind,'diameter_arrow_on_circle')
    def test_straight_obround_is_not_a_round_hole_or_rectangle(self):
        self.assertEqual([x.text for x in plan_feature('straight_obround',overall=23,width=15,count=2,
                                                       equal_semicircle_tangent_ends=True)],['23','15','R','2个长圆孔'])
        with self.assertRaises(ValueError):plan_feature('straight_obround',overall=23,width=15,equal_semicircle_tangent_ends=False)
    def test_dedup_uses_feature_not_same_number(self):
        a={'group_id':'outer','role':'width','text':'15'}; b={'group_id':'slot','role':'width','text':'15'}
        self.assertEqual(list(dimensions_to_emit([a,a,b])),[a,b])
        with self.assertRaises(ValueError):list(dimensions_to_emit([a,{**a,'text':'23'}]))

class PlacementRules(unittest.TestCase):
    F=(0,0,30,30)
    def test_picks_alternative_when_label_conflicts_with_b(self):
        a={'A':[p('preferred',4,4),p('alternate',8,4,2)],'B':[p('B only',4,4)]}
        self.assertEqual(reserve_placement_groups(a,[],self.F)['A'].name,'alternate')
    def test_leader_cannot_pass_through_other_labels(self):
        a={'A':[p('lead through B',18,18,leaders=(((8,5),(15,5)),)),p('alternate',18,18,2)],
           'B':[p('B only',9,4.5)]}
        self.assertEqual(reserve_placement_groups(a,[],self.F)['A'].name,'alternate')
    def test_same_annotation_text_cannot_sit_on_its_own_line(self):
        a={'A':[p('own line collision',4,4,leaders=(((2,4.2),(9,4.2)),))]}
        with self.assertRaises(NoPlacement):reserve_placement_groups(a,[],self.F)
    def test_visible_edge_clearance_and_search_failure(self):
        a={'A':[p('crowded',4,4)]}
        with self.assertRaises(NoPlacement):reserve_placement_groups(a,[Obstacle('visible outline',line=((2,5.1),(8,5.1)))],self.F)
    def test_new_leader_avoids_a_preexisting_protected_text_box(self):
        a={'A':[p('through title',15,15,leaders=(((3,4.5),(15,4.5)),))]}
        with self.assertRaises(NoPlacement):
            reserve_placement_groups(a,[Obstacle('existing note',poly=b(7,4),protect_graphics=True)],self.F)
    def test_stays_inside_paper(self):
        with self.assertRaises(NoPlacement):reserve_placement_groups({'A':[p('outside',29,2)]},[],self.F)
    def test_global_search_backtracks_instead_of_pushing_everything_into_one_zone(self):
        a={'A':[p('A near',3,3),p('A alternate',17,3,1)],
           'B':[p('B near',3,3),p('B far',24,3,8)]}
        r=reserve_placement_groups(a,[],self.F)
        self.assertEqual((r['A'].name,r['B'].name),('A alternate','B near'))

if __name__=='__main__':unittest.main()
