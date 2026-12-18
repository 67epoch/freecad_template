"""Check the geometry-dependent GB/T 4458.4 §5.7 / GB/T 16675.2 §4.2.2 slot profile.

This is a narrow check, not a general national-standard certification.
Coordinates and radii in candidate records refer to CAD model mm.
"""
from dataclasses import dataclass
from math import isfinite, dist
import re

_NUMBER=r'(?:\d+(?:\.\d+)?|\.\d+)'
_QUANTITY=re.compile(r'(\d+)\s*(?:个|处|[×xX])\s*(?:相同)?长圆(?:孔|槽)')

@dataclass(frozen=True)
class EndSlot:
    feature_id: str
    cap_centers: tuple
    cap_radius_mm: tuple
    two_parallel_tangents: bool
    two_semicircle_ends: bool
    @property
    def center_distance(self):return dist(*self.cap_centers)
    @property
    def width(self):return sum(self.cap_radius_mm)
    @property
    def overall(self):return self.center_distance+self.width
    def radius_determined(self,tol):
        if any(not isfinite(r) or r<=0 for r in self.cap_radius_mm):
            return False
        return self.two_parallel_tangents and self.two_semicircle_ends and self.center_distance>tol and abs(self.cap_radius_mm[0]-self.cap_radius_mm[1])<=tol

def check_group(slots,*,representative,overall_label,width_label,radius_label,quantity_label=None,quantity_target=None,tol=.02):
    """Return reasons that a candidate annotation group fails this profile.

    The quantity note spelling is a local implementation; the standard requires
    unambiguous quantity and dimensions, not this particular Chinese wording.
    """
    slots=tuple(slots)
    ids={s.feature_id for s in slots}
    if len(ids)!=len(slots) or not slots:return ['GBS01: missing or duplicate physical slot IDs']
    selected=next((s for s in slots if s.feature_id==representative),None)
    if selected is None:return ['GBS02: no physical representative slot']
    reasons=[]
    def match_value(label,value):
        return isinstance(label,str) and bool(re.fullmatch(_NUMBER,label.strip())) and abs(float(label)-value)<=tol
    if not match_value(overall_label,selected.overall):reasons.append('GBS03: overall length must measure both outside ends')
    if not match_value(width_label,selected.width):reasons.append('GBS04: width must measure the two straight tangent sides')
    if any(abs(s.overall-selected.overall)>tol or abs(s.width-selected.width)>tol or
           any(abs(a-b)>tol for a,b in zip(sorted(s.cap_radius_mm),sorted(selected.cap_radius_mm))) for s in slots):
        reasons.append('GBS05: grouped slots are not dimensionally identical')
    if len(slots)>1:
        form=_QUANTITY.fullmatch((quantity_label or '').strip())
        if not form or int(form[1])!=len(slots) or quantity_target!=representative:
            reasons.append('GBS06: repeated-slot quantity must unambiguously point to the representative slot')
    is_derived=all(s.radius_determined(tol) for s in slots)
    if is_derived:
        if radius_label is not None and radius_label.strip()!='R':
            reasons.append('GBS07: radius determined by width; if called out per Figure 30 use bare R')
    else:
        reasons.append('GBS08: this is not the verified equal-end obround of Figure 30; use an applicable profile')
    return reasons
