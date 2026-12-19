"""Native weldment fit checking. No inferred placement, welding, or strength claim."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import isfinite

from .modeling import _closed
from .signature import capture


@dataclass(frozen=True, slots=True, kw_only=True)
class Contact:
    first: str
    second: str
    expected_mm2: float
    tolerance_mm2: float = .01


@dataclass(frozen=True, slots=True)
class Fit:
    contacts_mm2: dict[tuple[str,str],float]
    member_digests: dict[str,str]


def _bbox_near(a,b,tol):
    return all(getattr(a,k+"Min") <= getattr(b,k+"Max")+tol and
               getattr(b,k+"Min") <= getattr(a,k+"Max")+tol for k in "XYZ")


def verify_fit(members, *, contacts: tuple[Contact,...], gap_tolerance_mm=1e-6,
               collision_limit_mm3=1e-6) -> Fit:
    """Validate explicitly placed native bodies, not mesh or inferred joins.

    Only declared planar mating pairs are evaluated for contact areas. All
    nearby pairs are checked for volume overlap. An unlisted pair is not
    asserted to have zero face contact. Callers must verify complete BOM
    scope, assembly positioning and process requirements separately.
    """
    import Part

    if len(members)<2 or not contacts:
        raise ValueError("at least two members and one designated contact are required")
    if any(not isfinite(x) or x<=0 for x in (gap_tolerance_mm,collision_limit_mm3)):
        raise ValueError("positive finite fit tolerances are required")
    owned=set()
    shapes={}
    for key,member in members.items():
        if not isinstance(key,str) or not key.strip() or member.Document is None:
            raise ValueError("a named, attached native member is required")
        identity=(member.Document.Name,member.Name)
        if identity in owned:
            raise ValueError("the same native body may not represent two BOM instances")
        owned.add(identity)
        shapes[key]=_closed(member)
    bbox={k:s.optimalBoundingBox(False,False) for k,s in shapes.items()}
    for k,l in combinations(shapes,2):
        if _bbox_near(bbox[k],bbox[l],gap_tolerance_mm):
            intersect=shapes[k].common(shapes[l]).Volume
            if intersect>collision_limit_mm3:
                raise ValueError(f"{k}/{l}: solid interference exceeds the limit")
    faces={}
    got={}
    for c in contacts:
        key=tuple(sorted((c.first,c.second)))
        if (key[0]==key[1] or key in got or any(k not in shapes for k in key)
                or not isfinite(c.expected_mm2) or not isfinite(c.tolerance_mm2)
                or c.expected_mm2<=0 or not 0<=c.tolerance_mm2<c.expected_mm2):
            raise ValueError("invalid or ambiguous mating-pair requirement")
        for k in key:
            if k not in faces:
                faces[k]=[(f,f.normalAt(0,0),f.optimalBoundingBox(False,False))
                          for f in shapes[k].Faces if isinstance(f.Surface,Part.Plane)]
        area=sum(f.common(g).Area for f,u,af in faces[key[0]] for g,v,ag in faces[key[1]]
                 if abs(u.dot(v)+1)<1e-8 and _bbox_near(af,ag,gap_tolerance_mm)
                 and f.distToShape(g)[0]<=gap_tolerance_mm)
        if abs(area-c.expected_mm2)>c.tolerance_mm2:
            raise ValueError(f"{key[0]}/{key[1]}: mating area differs from the drawing")
        got[key]=area
    return Fit(got,{k:capture(s).digest() for k,s in shapes.items()})
