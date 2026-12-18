"""Semantic dimension rules and deterministic constraint placement, independent of CAD UI.

Input geometry and ids must come from the selected view and an inspected CAD
feature. Rules describe graphic form and information, not manufacturing values.
"""
from dataclasses import dataclass
import math
from visual_clearance import line_gap, poly_gap, segment_distance

def _n(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
        raise ValueError('a positive dimension, in model mm/degrees, is required')
    return f'{value:g}'

@dataclass(frozen=True)
class Dimension:
    role:str
    text:str
    anchor_kind:str
    zone_order:tuple

# Priorities on where to search. The choice of a specific XY position is never fixed.
OUTER=('outside_near','outside_next','outside_other_side','auxiliary_view')
LOCAL=('feature_bay','outside_near','outside_other_side','auxiliary_view')
UP=('above','right','left','auxiliary_view')
SIDE=('right','left','above','auxiliary_view')

def plan_feature(kind,*,profile='GB',count=1,**m):
    if profile not in ('GB', 'project-signed'):
        raise ValueError('unknown drafting profile')
    if isinstance(count,bool) or not isinstance(count,int) or count<1:
        raise ValueError('physical group count is required')
    prefix=f'{count}×' if count>1 else ''
    if kind=='linear':
        return (Dimension('linear',_n(m['value']),'linear_witness_pair',OUTER),)
    if kind=='diameter':
        return (Dimension('diameter',prefix+'⌀'+_n(m['diameter']),'diameter_arrow_on_circle',LOCAL),)
    if kind=='fillet':
        return (Dimension('radius',prefix+'R'+_n(m['radius']),'radius_arrow_on_arc',LOCAL),)
    if kind=='chamfer':
        angle=float(_n(m['angle_deg']))
        if angle>=90:raise ValueError('chamfer angle outside this profile')
        if math.isclose(angle,45,abs_tol=1e-8):
            return (Dimension('chamfer',prefix+'C'+_n(m['leg']),'bevel_leader',LOCAL),)
        dims=(Dimension('chamfer_linear',_n(m['leg']),'bevel_witness_pair',LOCAL),
              Dimension('chamfer_angle',_n(angle)+'°','bevel_angle_arc',LOCAL))
        if count>1:
            dims+=(Dimension('quantity',f'{count}处相同倒角','group_leader_to_representative',LOCAL),)
        return dims
    if kind=='straight_obround':
        width=float(_n(m['width']));length=float(_n(m['overall']))
        if length<=width or not m.get('equal_semicircle_tangent_ends'):
            raise ValueError('shape must be a verified closed straight obround')
        q=(Dimension('length',_n(length),'slot_end_to_end',UP),
           Dimension('width',_n(width),'slot_tangent_to_tangent',SIDE),
           Dimension('radius','R','radius_arrow_on_end_arc',LOCAL))
        if count>1:q+=(Dimension('quantity',f'{count}个长圆孔','group_leader_to_representative',LOCAL),)
        return q
    raise ValueError(f'feature kind needs a validated rule: {kind}')

def dimensions_to_emit(records):
    """Each physical feature-group/role is controlled once; do not dedupe by text."""
    seen={}
    for rec in records:
        k=(rec['group_id'],rec['role'])
        if k in seen and seen[k]!=rec['text']:
            raise ValueError(f'conflicting dimensions for {k}')
        if k not in seen:
            seen[k]=rec['text']
            yield rec

@dataclass(frozen=True)
class Placement:
    name:str
    box:tuple      # four rotated glyph vertices in paper coordinates
    leaders:tuple  # two-point paper segments, exclude purposeful exact CAD anchor separately
    arrows:tuple   # polygons
    penalty:float=0.0
    zone:str=''

@dataclass(frozen=True)
class Obstacle:
    name:str
    poly:tuple=()
    line:tuple=()
    protect_graphics:bool=False

class NoPlacement(Exception):pass

class PlacementBudgetExceeded(NoPlacement):pass

def _inside_frame(box, frame, clearance):
    a,b,c,d=frame
    return all(a+clearance<=x<=c-clearance and b+clearance<=y<=d-clearance for x,y in box)

def reserve_placement_groups(options,obstacles,frame,*,gap=.32,node_limit=30000,pair_constraint=None,partial_constraint=None,ensemble_penalty=None):
    """Choose one candidate per annotation; all text/graphics clearances are hard filters.

    Candidates must already use the correct feature anchor. Do not pass a feature
    anchor itself as an obstacle segment; the renderer verifies physical contact.
    This planner is not a substitute for independent rendered-sheet readback.
    """
    if not options or not math.isfinite(gap) or gap<=0:raise ValueError('positive clearance and candidates required')
    def against_static(p):
        if not _inside_frame(p.box,frame,gap):return False
        if any(not _inside_frame(a,frame,gap) for a in p.arrows):return False
        if any(not _inside_frame(l,frame,gap) for l in p.leaders):return False
        if any(line_gap(*q,p.box)<gap for q in p.leaders):return False
        if any(poly_gap(p.box,q)<gap for q in p.arrows):return False
        for x in obstacles:
            if x.poly and poly_gap(p.box,x.poly)<gap:return False
            if x.line and line_gap(*x.line,p.box)<gap:return False
            if x.protect_graphics:
                if x.poly and (any(line_gap(*a,x.poly)<gap for a in p.leaders) or
                               any(poly_gap(a,x.poly)<gap for a in p.arrows)):return False
                if x.line and (any(segment_distance(*a,*x.line)<gap for a in p.leaders) or
                               any(line_gap(*x.line,a)<gap for a in p.arrows)):return False
        return True
    def clash(p,q):
        if pair_constraint is not None and not pair_constraint(p,q):return True
        if poly_gap(p.box,q.box)<gap:return True
        if any(line_gap(*l,q.box)<gap for l in p.leaders):return True
        if any(line_gap(*l,p.box)<gap for l in q.leaders):return True
        if any(poly_gap(x,q.box)<gap for x in p.arrows):return True
        if any(poly_gap(x,p.box)<gap for x in q.arrows):return True
        if any(segment_distance(*a,*b)<gap for a in p.leaders for b in q.leaders):return True
        if any(poly_gap(a,b)<gap for a in p.arrows for b in q.arrows):return True
        if any(line_gap(*a,b)<gap for a in p.leaders for b in q.arrows):return True
        if any(line_gap(*a,b)<gap for a in q.leaders for b in p.arrows):return True
        return False

    available={u:tuple(sorted((p for p in v if against_static(p)),key=lambda p:(p.penalty,p.name))) for u,v in options.items()}
    empty=sorted(u for u,v in available.items() if not v)
    if empty:raise NoPlacement('No valid zone: '+', '.join(empty))
    keys=sorted(available,key=lambda k:(len(available[k]),k))
    lower=[0.]*(len(keys)+1)
    for j in range(len(keys)-1,-1,-1):lower[j]=lower[j+1]+available[keys[j]][0].penalty
    choice={}; best=None; score=math.inf; explored=0
    def search(i,spent):
        nonlocal best,score,explored
        explored+=1
        if explored>node_limit:raise PlacementBudgetExceeded('Search budget reached; move/scale views, or supply usable candidate zones')
        if spent+lower[i]>=score:return
        if i==len(keys):
            extra=ensemble_penalty(choice) if ensemble_penalty is not None else 0.
            if not math.isfinite(extra) or extra<0:raise ValueError('layout balance score must be nonnegative and finite')
            if spent+extra<score:best=dict(choice);score=spent+extra
            return
        k=keys[i]
        for p in available[k]:
            if spent+p.penalty+lower[i+1]>=score:continue
            if any(clash(p,a) for a in choice.values()):continue
            choice[k]=p
            if partial_constraint is None or partial_constraint(choice):search(i+1,spent+p.penalty)
            del choice[k]
    search(0,0.)
    if best is None:raise NoPlacement('All remaining placements conflict; reflow or add an auxiliary view')
    return best
