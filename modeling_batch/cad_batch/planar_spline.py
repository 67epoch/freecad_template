"""Exact nonperiodic planar B-splines for native Sketcher wire profiles."""
from dataclasses import dataclass
from itertools import groupby
from math import isfinite


@dataclass(frozen=True, slots=True, kw_only=True)
class ClampedSpline:
    poles_xy: tuple[tuple[float,float], ...]
    knots_expanded: tuple[float, ...]
    degree: int
    weights: tuple[float, ...] = ()

    def knot_table(self):
        poles,knots,p=self.poles_xy,self.knots_expanded,self.degree
        if (type(p) is not int or not 1<=p<=10 or len(poles)<=p or
                len(knots)!=len(poles)+p+1 or
                any(len(xy)!=2 or not all(map(isfinite,xy)) for xy in poles) or
                not all(map(isfinite,knots)) or
                any(b<a for a,b in zip(knots,knots[1:])) or
                self.weights and (len(self.weights)!=len(poles) or
                                  any(not isfinite(w) or w<=0 for w in self.weights))):
            raise ValueError("invalid poles, clamped knot vector or positive weights")
        groups=tuple((k,sum(1 for _ in values)) for k,values in groupby(knots))
        if len(groups)<2 or (groups[0][1],groups[-1][1])!=(p+1,p+1) or any(n>p for _,n in groups[1:-1]):
            raise ValueError("a continuous, clamped, nonperiodic source spline is required")
        return groups


def native_geometry(spec: ClampedSpline):
    """Construct a native BSplineCurve without meshing or a fit-point refit."""
    table=spec.knot_table()
    import FreeCAD as A, Part
    curve=Part.BSplineCurve()
    args=([A.Vector(x,y,0.) for x,y in spec.poles_xy],
          [count for _,count in table],[k for k,_ in table],False,spec.degree)
    if spec.weights: curve.buildFromPolesMultsKnots(*args,list(spec.weights))
    else: curve.buildFromPolesMultsKnots(*args)
    return curve
