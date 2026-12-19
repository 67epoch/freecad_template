"""Reusable drawing-defined planar features. Inputs use mm."""
from __future__ import annotations

from math import hypot, isfinite
from typing import Literal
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


def radial_slotted_opening(
    center: Point2, *, core_radius: float, reach_radius: float, slot_width: float,
    count: int, phase_rad: float = 0., kind: Literal["outward_slots", "inward_tabs"] = "outward_slots",
) -> Loop:
    """Circular opening with equal radial slots or tabs on concentric circles.

    Width is the straight, perpendicular distance between slot sides. Slots
    are empty regions within the same closed loop, not separate hole centers.
    """
    from math import asin, cos, pi, sin, tau

    if (not all(map(isfinite, (*center,core_radius,reach_radius,slot_width,phase_rad)))
            or not 0 < slot_width / 2 < core_radius < reach_radius
            or type(count) is not int or count not in range(2,257)
            or kind not in ("outward_slots", "inward_tabs")):
        raise ValueError("finite dimensions and two or more valid radial slots required")
    start_angle=phase_rad % tau
    pitch=tau/count
    inner_half=asin(slot_width/(2*core_radius))
    outer_half=asin(slot_width/(2*reach_radius))
    if not inner_half < pi/count - 1e-9:
        raise ValueError("adjacent radial slots touch or overlap at the core")
    def point(radius,theta):
        a,b=center
        return a+radius*cos(theta),b+radius*sin(theta)
    if kind=="inward_tabs":
        active_radius, between_radius = core_radius, reach_radius
        active_half, between_half = inner_half, outer_half
    else:
        active_radius, between_radius = reach_radius, core_radius
        active_half, between_half = outer_half, inner_half
    edges=[]
    for i in range(count):
        a=start_angle+i*pitch
        b=start_angle+((i+1)%count)*pitch
        active_first=point(active_radius,a-active_half)
        active_last=point(active_radius,a+active_half)
        inter_first=point(between_radius,a+between_half)
        inter_last=point(between_radius,b-between_half)
        edges.extend((Arc(active_first,point(active_radius,a),active_last),
                      Line(active_last,inter_first),
                      Arc(inter_first,point(between_radius,a+pitch/2),inter_last),
                      Line(inter_last,point(active_radius,b-active_half))))
    return tuple(edges)
