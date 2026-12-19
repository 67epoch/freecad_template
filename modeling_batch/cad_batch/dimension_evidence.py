"""Source-to-recipe binding for linear dimensions in one normalized drawing view."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum
from math import dist, hypot, isfinite

from .modeling import Point2


class NumericBasis(str, Enum):
    GEOMETRY = "measured geometry"
    NOMINAL = "printed nominal"
    OVERRIDE = "explicit override"


@dataclass(frozen=True, slots=True, kw_only=True)
class Requirement:
    field: str
    drawing_code: str
    revision: str
    view: str
    feature: str
    value_mm: float
    endpoints: tuple[Point2, Point2]
    direction: Point2
    nominal_tolerance_mm: float = 0.0


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence:
    field: str
    drawing_code: str
    revision: str
    view: str
    feature: str
    dimension_id: str
    witnesses: tuple[Point2, Point2]
    direction: Point2
    basis: NumericBasis
    value_mm: float


def _finite_geometry(points, direction):
    return (len(points) == 2 and all(len(p) == 2 and all(map(isfinite,p)) for p in points)
            and len(direction) == 2 and all(map(isfinite,direction))
            and abs(hypot(*direction)-1) < 1e-8)


def verify_dimensions(requirements: tuple[Requirement,...], proof: tuple[Evidence,...],
                      *, witness_tol_mm=1e-4) -> tuple[str,...]:
    """Return hold reasons. Feature endpoints must come from independent view geometry.

    Inputs are pre-normalized into a common view in mm, not text insertion
    coordinates. The caller chooses a semantic field and the normalized
    measurement direction, and must not derive target endpoints by copying
    the candidate dimension's witnesses. Linear dimensions only.
    """
    if not isfinite(witness_tol_mm) or not 0<witness_tol_mm<=.01:
        raise ValueError("dimension witness tolerance must be in (0, 0.01] mm")
    required=Counter(x.field for x in requirements)
    observed=Counter(x.field for x in proof)
    out=[]
    if not requirements or set(required)!=set(observed) or any(n!=1 for n in (*required.values(),*observed.values())):
        return ("dimension bindings require exactly one record per declared recipe field",)
    dims=Counter((q.drawing_code,q.revision,q.view,q.dimension_id) for q in proof)
    incoming={x.field:x for x in proof}
    for r in requirements:
        e=incoming[r.field]
        why=None
        a,b=r.endpoints,e.witnesses
        scope=(r.field,r.drawing_code,r.revision,r.view,r.feature)
        if any(not q.strip() for q in (*scope,e.dimension_id)):
            why="unidentified dimension or target feature"
        elif scope!=(e.field,e.drawing_code,e.revision,e.view,e.feature):
            why="drawing, revision, view or feature differs"
        elif dims[(e.drawing_code,e.revision,e.view,e.dimension_id)]!=1:
            why="one annotation reused across multiple recipe fields"
        elif not (_finite_geometry(a,r.direction) and _finite_geometry(b,e.direction)
                   and all(isfinite(v) and v>0 for v in (r.value_mm,e.value_mm))
                   and isfinite(r.nominal_tolerance_mm) and 0<=r.nominal_tolerance_mm<=.5
                   and isinstance(e.basis,NumericBasis)):
            why="invalid evidence or numerical basis"
        elif min(max(dist(a[0],b[j]),dist(a[1],b[1-j])) for j in (0,1))>witness_tol_mm:
            why="witnesses do not touch the intended feature"
        elif min(dist(r.direction, e.direction),
                 dist(r.direction,tuple(-n for n in e.direction)))>1e-8:
            why="measurement direction does not match"
        elif e.basis is NumericBasis.OVERRIDE:
            why="overridden dimension needs independent review"
        else:
            projected=abs(sum((p-q)*u for p,q,u in zip(*a,r.direction,strict=True)))
            allowed=max(witness_tol_mm,r.nominal_tolerance_mm if e.basis is NumericBasis.NOMINAL else 0.)
            if not projected or abs(projected-e.value_mm)>allowed or abs(r.value_mm-e.value_mm)>witness_tol_mm:
                why="recipe value, source value or witnessed geometry disagree"
        if why:
            out.append(f"{r.field}: {why}")
    return tuple(out)
