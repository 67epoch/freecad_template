"""Fail-closed, staged drafting layout for adapter-provided paper-space candidates."""
from dataclasses import dataclass
from enum import IntEnum
from math import dist, isfinite
from types import MappingProxyType
from dimension_policy import (
    NoPlacement, Obstacle, Placement, PlacementBudgetExceeded, reserve_placement_groups,
)
from visual_clearance import line_gap, segment_distance
from zone_balance import ZonePolicy

CLEARANCE_FLOOR_MM=.32
ANCHOR_TOL_MM=.05

class Stage(IntEnum):
    PREFERRED=0
    SAME_SIDE_NEW_LANE=1
    ANOTHER_SIDE_SAME_VIEW=2
    REFLOW_VIEWS=3
    ANOTHER_EXISTING_VIEW=4
    DETAIL_VIEW=5
    APPROVED_LARGER_SHEET=6

# Mark deliberate own-view contact separately. Arrow tips/witnesses cannot
# use this exception against text, sheet furniture, another annotation or view.
HARD_AREAS={'title_block','frame_mark','bom','notes','label_keepout',
            'section_mark','weld_mark','other_view','dimension_graphic'}

@dataclass(frozen=True)
class Meaning:
    id:str
    feature_id:str
    text:str
    role:str
    initial_view:str
    font_mm:float=3.5

@dataclass(frozen=True)
class Keepout:
    id:str
    kind:str
    view:str=''
    line:tuple=()
    polygon:tuple=()
    def validate(self):
        if self.kind not in HARD_AREAS|{'own_outline','hidden_edge','centerline'}:
            raise ValueError(f'Unknown keep-out class {self.kind}')
        if bool(self.line)==bool(self.polygon):
            raise ValueError('exactly one keep-out geometry required')
        if self.kind in {'own_outline','hidden_edge','centerline'} and not self.view:
            raise ValueError('projected geometry requires view identity')

@dataclass(frozen=True)
class Contact:
    obstacle_id:str
    graphic:str               # segment or arrow
    index:int
    point:tuple=()
    kind:str='anchor'         # anchor or projection_witness
    proof:str=''              # matching projection reference, not a reason to waive text clearance

@dataclass(frozen=True)
class Candidate:
    stage:Stage
    feature_id:str
    role:str
    text:str
    view:str
    font_mm:float
    placement:Placement
    anchor_proof:str
    line_roles:tuple=()
    contacts:tuple=()
    alignment_verified:bool=True
    rail:tuple=()  # (side, interval_start, interval_end, distance_from_view, role)

@dataclass(frozen=True)
class Sheet:
    id:str
    stage:Stage
    frame:tuple
    keepouts:tuple
    candidates:dict
    sheet_format:str='A4'
    rebuild_proof:str=''
    zone_policy:ZonePolicy|None=None

@dataclass(frozen=True)
class LayoutResult:
    stage:Stage
    sheet_id:str
    placements:dict
    attempts:tuple

class BlockedLayout(NoPlacement):
    def __init__(self,message,attempts):
        super().__init__(message)
        self.attempts=tuple(attempts)

def _touches(p,seg):
    return segment_distance(p,p,*seg)<=ANCHOR_TOL_MM

def _same_endpoint(a,b,p):
    return min(dist(a,p),dist(b,p))<=ANCHOR_TOL_MM

def _protected_shape_collides_graphic(ob,pts,is_arrow,gap):
    if ob.line:
        if is_arrow:return line_gap(*ob.line,pts)<gap
        return segment_distance(*ob.line,*pts)<gap
    if is_arrow:
        from visual_clearance import poly_gap
        return poly_gap(ob.polygon,pts)<gap
    return line_gap(*pts,ob.polygon)<gap

def _permitted_contact(c,ob,pts,typ,i):
    for proof in c.contacts:
        if (proof.obstacle_id,proof.graphic,proof.index)!=(ob.id,typ,i) or not proof.proof:
            continue
        if proof.kind=='anchor':
            if len(proof.point)!=2 or not ob.line or not _touches(proof.point,ob.line):
                continue
            if typ=='arrow':
                # SVG adapter contract: vertex zero is the tip.
                if dist(pts[0],proof.point)<=ANCHOR_TOL_MM:return True
            elif _same_endpoint(*pts,proof.point):
                # Interior of the graphic must not run collinearly along the obstacle.
                direction=pts[1][0]-pts[0][0],pts[1][1]-pts[0][1]
                edge=ob.line[1][0]-ob.line[0][0],ob.line[1][1]-ob.line[0][1]
                if abs(direction[0]*edge[1]-direction[1]*edge[0])>.001:return True
        if (proof.kind=='projection_witness' and typ=='segment' and
            c.line_roles[i]=='witness' and ob.kind=='own_outline' and ob.line):
            # One justified transverse crossing through that same view is permitted;
            # near misses and running along projected outline are not waivers.
            a,b=pts;q,r=ob.line
            def s(u,v,w):return (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
            if s(a,b,q)*s(a,b,r)<0 and s(q,r,a)*s(q,r,b)<0:return True
    return False

def _reject(c,m,obstacles,gap):
    if (c.feature_id,c.role,c.text)!=(m.feature_id,m.role,m.text):
        return 'dimension text, role or physical feature changed'
    if not c.anchor_proof or not c.alignment_verified:
        return 'missing real feature anchor or view alignment'
    if not isfinite(c.font_mm) or abs(c.font_mm-m.font_mm)>1e-8:
        return 'font size changed'
    if c.stage<Stage.ANOTHER_EXISTING_VIEW and c.view!=m.initial_view:
        return 'another view before permitted fallback'
    if len(c.line_roles)!=len(c.placement.leaders):
        return 'dimension line metadata missing'
    for ob in obstacles:
        if ob.kind in HARD_AREAS:
            # Passed to ordinary hard keepout solver.
            continue
        if ob.view!=c.view:
            if (any(_protected_shape_collides_graphic(ob,g,False,gap) for g in c.placement.leaders) or
                any(_protected_shape_collides_graphic(ob,g,True,gap) for g in c.placement.arrows)):
                return f'foreign-view geometry {ob.id} is protected'
            continue
        for typ,items in [('segment',c.placement.leaders),('arrow',c.placement.arrows)]:
            for i,pts in enumerate(items):
                if _protected_shape_collides_graphic(ob,pts,typ=='arrow',gap) and not _permitted_contact(c,ob,pts,typ,i):
                    return f'{typ} interferes with {ob.kind} {ob.id}'
    return None

def _rails_ok(a,b,gap):
    if not a.rail or not b.rail or a.view!=b.view:return True
    sa,x0,x1,da,ka=a.rail
    sb,y0,y1,db,kb=b.rail
    if sa!=sb:return True
    def nest(outer0,outer1,inner0,inner1):
        return outer0<=inner0 and inner1<=outer1 and (inner0-outer0>ANCHOR_TOL_MM or outer1-inner1>ANCHOR_TOL_MM)
    if ka=='overall' and kb=='local' and nest(x0,x1,y0,y1):return da>=db+gap
    if kb=='overall' and ka=='local' and nest(y0,y1,x0,x1):return db>=da+gap
    return True

def solve_fallback(meanings,sheets,*,approved_formats=('A4',),clearance_mm=CLEARANCE_FLOOR_MM,node_limit=30000):
    """Find the first feasible layout stage, then choose minimum soft penalty.

    Adapter supplies candidate SVG-space geometry separately for each coherent
    sheet/view layout. Local placement choices never mix two sheet scenarios.
    """
    meanings=tuple(meanings); sheets=tuple(sheets)
    if not isfinite(clearance_mm) or clearance_mm<CLEARANCE_FLOOR_MM:
        raise ValueError('cannot lower project clearance floor')
    if not isinstance(node_limit,int) or not 1<=node_limit<=100000:
        raise ValueError('invalid bounded search budget')
    if not meanings or not sheets or len(sheets)>12:
        raise ValueError('require complete meaning list and at most 12 sheet scenarios')
    expected={m.id:m for m in meanings}
    if len(expected)!=len(meanings) or any(not m.id or not m.text or not m.initial_view or not m.feature_id or not isfinite(m.font_mm) or m.font_mm<=0 for m in meanings):
        raise ValueError('invalid or duplicate dimension semantics')
    if len({s.id for s in sheets})!=len(sheets):
        raise ValueError('duplicate sheet scenario IDs')
    for s in sheets:
        if set(s.candidates)!=set(expected):raise ValueError(f'{s.id}: lost or unexpected dimension group')
        if len({o.id for o in s.keepouts})!=len(s.keepouts):raise ValueError(f'{s.id}: duplicate obstacle IDs')
        for o in s.keepouts:o.validate()
        if s.zone_policy:s.zone_policy.validate(expected)
        if sum(map(len,s.candidates.values()))>1500:raise ValueError(f'{s.id}: candidate enumeration is unbounded')
        for a in s.candidates.values():
            if len({x.placement.name for x in a})!=len(a):raise ValueError(f'{s.id}: ambiguous candidate names')
    trace=[]
    for stage in Stage:
        solved=[]
        for s in sorted(sheets,key=lambda x:x.id):
            if s.stage>stage:continue
            if s.sheet_format not in approved_formats:
                trace.append((stage.name,s.id,'format not approved'))
                continue
            if s.stage>=Stage.REFLOW_VIEWS and not s.rebuild_proof:
                trace.append((stage.name,s.id,'missing coherent view/frame regeneration proof'))
                continue
            if len(s.frame)!=4 or not all(isfinite(v) for v in s.frame) or s.frame[0]>=s.frame[2] or s.frame[1]>=s.frame[3]:
                raise ValueError(f'{s.id}: invalid sheet frame')
            accepted={}; refused=[]; chosen_types={}; by_object={}
            for annotation_id,meaning in expected.items():
                cands=[]
                for item in s.candidates[annotation_id]:
                    if item.stage>stage:continue
                    p=item.placement
                    reason=_reject(item,meaning,s.keepouts,clearance_mm)
                    if item.stage in {Stage.REFLOW_VIEWS,Stage.DETAIL_VIEW,Stage.APPROVED_LARGER_SHEET} and s.stage<item.stage:
                        reason='new view/layout or larger sheet needs its own coherent regenerated scenario'
                    if not isfinite(p.penalty) or p.penalty<0:reason='invalid ranking penalty'
                    if not reason and s.zone_policy:reason=s.zone_policy.objection(annotation_id,p)
                    if item.rail:
                        side,lo,hi,dist_to_outline,kind=item.rail
                        if (side not in {'H+','H-','V+','V-'} or kind not in {'overall','local','location'} or
                            not all(isfinite(t) for t in (lo,hi,dist_to_outline)) or lo>=hi or dist_to_outline<=0):
                            reason='invalid rail ordering evidence'
                    if reason:refused.append(f'{annotation_id}/{p.name}: {reason}');continue
                    # Rank lower-step solutions within the already-fixed stage.
                    clone=Placement(p.name,p.box,p.leaders,p.arrows,p.penalty,p.zone)
                    cands.append(clone);chosen_types[annotation_id,p.name]=item;by_object[id(clone)]=item
                accepted[annotation_id]=cands
            if any(not a for a in accepted.values()):
                why=', '.join(k for k,a in accepted.items() if not a)
                trace.append((stage.name,s.id,'no candidate for '+why+'; '+'; '.join(refused[:12])))
                continue
            obs=[Obstacle(o.id,o.polygon,o.line,o.kind in HARD_AREAS) for o in s.keepouts]
            try:
                take=reserve_placement_groups(accepted,obs,s.frame,gap=clearance_mm,node_limit=node_limit,
                                             pair_constraint=lambda p,q:_rails_ok(by_object[id(p)],by_object[id(q)],clearance_mm),
                                             partial_constraint=s.zone_policy.within_capacity if s.zone_policy else None,
                                             ensemble_penalty=s.zone_policy.soft_cost if s.zone_policy else None)
            except PlacementBudgetExceeded as e:
                trace.append((stage.name,s.id,str(e)))
                # Exhausted search is not proof that the preferred stage has no solution.
                raise BlockedLayout('Search budget exceeded; refine candidates before release',trace) from e
            except NoPlacement as e:
                trace.append((stage.name,s.id,str(e)))
                continue
            chosen={k:chosen_types[k,p.name] for k,p in take.items()}
            solved.append((sum(v.placement.penalty for v in chosen.values())+
                           (s.zone_policy.soft_cost(take) if s.zone_policy else 0.),s.id,chosen))
        if solved:
            _,sid,chosen=min(solved,key=lambda x:(x[0],x[1]))
            return LayoutResult(stage,sid,MappingProxyType(chosen),tuple(trace))
    raise BlockedLayout('No legal drawing layout; release blocked',trace)
