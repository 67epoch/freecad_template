"""Reusable drawing-defined planar features. Inputs use mm."""
from __future__ import annotations

from math import hypot, isfinite
from .modeling import Arc, Circle, Figure, Line, Loop, Point2


def obround(center_a: Point2, center_b: Point2, *, width: float) -> Loop:
    """Closed slot from the actual two arc centers and slot width.

    Total length is center distance + width. Do not pass overall endpoints.
    """
    if not all(map(isfinite, (*center_a, *center_b, width))) or width <= 0:
        raise ValueError("slot requires finite coordinates and a positive width")
    dx, dy = (center_b[0]-center_a[0], center_b[1]-center_a[1])
    distance = hypot(dx, dy)
    if not isfinite(distance) or distance <= 1e-6:
        raise ValueError("slot centers must be distinct")
    ux, uy = dx/distance, dy/distance
    r = width/2

    def p(c: Point2, along: float = 0, across: float = 0) -> Point2:
        return c[0]+along*ux-across*uy, c[1]+along*uy+across*ux

    al, bl, bh, ah = p(center_a, across=-r), p(center_b, across=-r), p(center_b, across=r), p(center_a, across=r)
    return (Line(al,bl), Arc(bl,p(center_b,along=r),bh), Line(bh,ah), Arc(ah,p(center_a,along=-r),al))


def hole_row(first: Point2, *, pitch: Point2, count: int, diameter: float) -> tuple[Circle, ...]:
    """Translate an explicitly dimensioned hole count along a signed pitch vector."""
    if type(count) is not int or count < 1:
        raise ValueError("hole count must be a positive integer")
    if diameter <= 0 or not all(map(isfinite, (*first, *pitch, diameter))):
        raise ValueError("hole position, pitch and diameter must be finite; diameter must be positive")
    if count > 1 and hypot(*pitch) <= diameter:
        raise ValueError("holes overlap or touch")
    points = tuple((first[0]+i*pitch[0], first[1]+i*pitch[1]) for i in range(count))
    if not all(isfinite(x) for p in points for x in p) or len(set(points)) != count:
        raise ValueError("hole array cannot be represented at these coordinates")
    return tuple(Circle(p,diameter/2) for p in points)


def rounded_rectangle(width: float, height: float, radius: float) -> Loop:
    """An axis-aligned rounded blank with its lower-left bounding corner at zero."""
    from math import sqrt

    if not all(map(isfinite,(width,height,radius))) or not 0 < 2*radius < min(width,height):
        raise ValueError("the corner radius must fit both sides")
    w,h,r=width,height,radius
    j=r/sqrt(2)
    return (Line((r,0),(w-r,0)),Arc((w-r,0),(w-r+j,r-j),(w,r)),
            Line((w,r),(w,h-r)),Arc((w,h-r),(w-r+j,h-r+j),(w-r,h)),
            Line((w-r,h),(r,h)),Arc((r,h),(r-j,h-r+j),(0,h-r)),
            Line((0,h-r),(0,r)),Arc((0,r),(r-j,r-j),(r,0)))


def annulus(*, outer_diameter: float, inner_diameter: float) -> Figure:
    """Concentric section from the two controlled diameters, in millimetres."""
    if not all(map(isfinite, (outer_diameter, inner_diameter))) or not 0 < inner_diameter < outer_diameter:
        raise ValueError("annulus needs distinct, positive finite inner and outer diameters")
    r = outer_diameter / 2
    return Figure((Arc((r, 0), (0, r), (-r, 0)), Arc((-r, 0), (0, -r), (r, 0))),
                  holes=(Circle((0, 0), inner_diameter / 2),))
