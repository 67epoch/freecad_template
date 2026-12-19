"""Audit a straight stock silhouette in an already registered drawing view."""
from __future__ import annotations

from dataclasses import dataclass
from math import dist, isfinite
from typing import TypeAlias

Point: TypeAlias = tuple[float,float]
Segment: TypeAlias = tuple[Point,Point]

@dataclass(frozen=True, slots=True, kw_only=True)
class StockView:
    witness: str
    axis_sides: tuple[Segment,Segment]
    end_edges: tuple[Segment,Segment]
    other_feature_witnesses: tuple[str,...] = ()

def verify_square_end_stock(view: StockView, *, length_mm: float, width_mm: float,
                            numerical_tol_mm: float = 1e-4) -> tuple[str,...]:
    """One closed projected rectangle, with dimensions tied to its own edges.

    The caller must resolve revision, view, scale, ownership of ends and all
    potentially material-altering details from source. Do not replace a hidden
    or absent end with a guessed segment. This does not establish bore/wall or
    assert the absence of weld preparation not shown by the source.
    """
    def positive(x):return type(x) in (int,float) and isfinite(x) and x>0
    if not all(map(positive,(length_mm,width_mm,numerical_tol_mm))) or numerical_tol_mm>.01:
        raise ValueError("positive dimensions and measurement precision ≤0.01 mm required")
    if (not view.witness.strip() or len(view.axis_sides)!=2 or len(view.end_edges)!=2
            or any(len(e)!=2 or any(len(p)!=2 or any(not isfinite(v) for v in p) for p in e)
                   for e in (*view.axis_sides,*view.end_edges))):
        raise ValueError("registered witness and four finite observed segments required")
    a,b=view.axis_sides
    if dist(a[0],b[0]) > dist(a[0],b[1]):b=b[::-1]
    err=[]
    if any(abs(dist(*x)-length_mm)>numerical_tol_mm for x in (a,b)):
        err.append("opposite straight edges do not match stock length")
    v=tuple((q-p)/length_mm for p,q in zip(*a,strict=True))
    for i in (0,1):
        w=tuple(q-p for p,q in zip(a[i],b[i],strict=True))
        if abs(dist(a[i],b[i])-width_mm)>numerical_tol_mm or abs(sum(u*c for u,c in zip(v,w,strict=True)))>numerical_tol_mm:
            err.append(f"end {i+1} is not square at stock width")
    def fits(i,edge):
        return min(max(dist(a[i],edge[j]),dist(b[i],edge[1-j])) for j in (0,1))<=numerical_tol_mm
    if not any(fits(0,view.end_edges[j]) and fits(1,view.end_edges[1-j]) for j in (0,1)):
        err.append("two observed closing end edges are not aligned")
    if view.other_feature_witnesses:
        err.append("other source geometry needs ownership or machining review")
    return tuple(err)
