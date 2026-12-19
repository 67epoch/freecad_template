"""Native linear stock with controlled end and one-wall machining operations."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, pi

from .modeling import Figure, Loop, Plane, _closed, _imports, _sketch


@dataclass(frozen=True, slots=True, kw_only=True)
class EndRelief:
    contour: Loop
    length_mm: float
    depth_mm: float


@dataclass(frozen=True, slots=True, kw_only=True)
class WallBore:
    x_mm: float
    station_mm: float
    plane_y_mm: float
    radius_mm: float
    wall_mm: float


def _pocket(doc, body, *, name, profile, previous, depth, expected_volume=None):
    prev=previous
    if prev is None or not isfinite(depth) or depth<=0:
        raise ValueError("one actual base solid and positive pocket depth required")
    volume=prev.Shape.Volume
    obj=body.newObject("PartDesign::Pocket",name)
    try:
        obj.Profile=profile
        obj.Length=depth
        obj.Refine=True
        doc.recompute()
        removed=volume-_closed(body).Volume
        if removed<=1e-7 or (expected_volume is not None and abs(removed-expected_volume)>1e-4):
            raise ValueError("pocket did not remove the declared material volume")
    except Exception:
        doc.removeObject(obj.Name);doc.removeObject(profile.Name);body.Tip=prev;prev.Visibility=True
        doc.recompute()
        raise
    profile.Visibility=False
    prev.Visibility=False
    return obj


def mill_end(doc, body, cut: EndRelief):
    """Cut a source-confirmed closed footprint axially from the positive end."""
    shape=_closed(body)
    if (not all(map(isfinite,(cut.length_mm,cut.depth_mm))) or not 0<cut.depth_mm<cut.length_mm
            or abs(shape.optimalBoundingBox(False,False).ZMax-cut.length_mm)>1e-6
            or doc.getObject("EndNotch") or doc.getObject("ClearEndProfile")):
        raise ValueError("relief must have a positive partial axial depth at the declared end")
    previous=body.Tip
    profile=_sketch(body,"ClearEndProfile",Figure(cut.contour),Plane(origin=(0,0,cut.length_mm)))
    doc.recompute()
    return _pocket(doc,body,name="EndNotch",profile=profile,previous=previous,depth=cut.depth_mm)


def drill_one_wall(doc, body, cut: WallBore):
    """Bore along +Y, checked against a complete cylinder through one flat wall.

    Caller must establish which face owns the hole from source drawings; it
    is not inferred by look-alike circle locations or by near face ranking.
    """
    A,Part=_imports();shape=_closed(body)
    if (not all(map(isfinite,(cut.x_mm,cut.station_mm,cut.plane_y_mm,cut.radius_mm,cut.wall_mm)))
            or min(cut.radius_mm,cut.wall_mm)<=0 or doc.getObject("DrillProfile")
            or doc.getObject("OneWallDrill")):
        raise ValueError("positive bore dimensions and an explicit unused operation required")
    V=A.Vector
    point=V(cut.x_mm,cut.plane_y_mm,cut.station_mm)
    tube=Part.makeCylinder(cut.radius_mm,cut.wall_mm,point,V(0,1,0))
    expected=pi*cut.radius_mm**2*cut.wall_mm
    if abs(shape.common(tube).Volume-expected)>1e-4:
        raise ValueError("bore envelope is not entirely in the declared wall")
    previous=body.Tip
    profile=body.newObject("Sketcher::SketchObject","DrillProfile")
    profile.Placement=A.Placement(V(0,cut.plane_y_mm,0),A.Rotation(V(1,0,0),90))
    profile.addGeometry(Part.Circle(V(cut.x_mm,cut.station_mm,0),V(0,0,1),cut.radius_mm),False)
    doc.recompute()
    return _pocket(doc,body,name="OneWallDrill",profile=profile,previous=previous,depth=cut.wall_mm,expected_volume=expected)


@dataclass(frozen=True, slots=True, kw_only=True)
class ObliqueStockEnd:
    """Positions of a planar cut at both X extremes, measured from stock start."""
    x_min_end_z_mm: float
    x_max_end_z_mm: float


def miter_stock_start(doc, body, cut: ObliqueStockEnd):
    """Machine a planar, full-section start miter; reject cuts at the far end."""
    from .modeling import polygon

    shape = _closed(body)
    bb = shape.optimalBoundingBox(False, False)
    near, far = cut.x_min_end_z_mm, cut.x_max_end_z_mm
    if (not all(map(isfinite, (near, far))) or abs(near-far) < 1e-5
            or min(near, far) < bb.ZMin - 1e-7 or max(near, far) >= bb.ZMax - 1e-5
            or bb.XLength <= 0 or bb.YLength <= 0 or doc.getObject("StockStartMiter")):
        raise ValueError("partial start miter and unique operation required")
    slope = (far-near)/bb.XLength
    a, b = bb.XMin-1., bb.XMax+1.
    floor = bb.ZMin-2.-abs(slope)
    outline = polygon(((a,floor),(b,floor),(b,far+slope),(a,near-slope)))
    prev = body.Tip
    profile = _sketch(body, "MiterProfile", Figure(outline),
                      Plane(origin=(0.,bb.YMin-1.,0.),u=(1.,0.,0.),
                            v=(0.,0.,1.),normal=(0.,-1.,0.)))
    doc.recompute()
    return _pocket(doc,body,name="StockStartMiter",profile=profile,previous=prev,depth=bb.YLength+2.)


def drill_profile_pattern(doc, body, *, plane: Plane, holes, depth_mm: float):
    """Perpendicular bores in an explicitly registered face, including a V-groove entry.

    The plane and depth must be source-registered. Each cylinder must intersect
    exactly one continuous material interval; do not assume equal wall depths.
    """
    from .modeling import Circle
    from math import dist

    A, Part = _imports()
    if (not holes or not all(map(isfinite, (depth_mm,*plane.origin,*plane.u,*plane.v,*plane.normal)))
            or depth_mm <= 0 or any(doc.getObject(key) for key in ("ProfileBores","ProfileBoreCenters"))):
        raise ValueError("positive depth and unique nonempty bore group required")
    u, v, n = map(lambda t: A.Vector(*t), (plane.u,plane.v,plane.normal))
    if any(abs(x.Length-1.)>1e-8 for x in (u,v,n)) or (u.cross(v)-n).Length>1e-8:
        raise ValueError("right-handed unit support required")
    s = _closed(body)
    o = A.Vector(*plane.origin)
    expected = 0.
    for i,h in enumerate(holes):
        if (not isinstance(h,Circle) or h.radius <= 0 or not all(map(isfinite,(*h.center,h.radius)))
                or any(dist(h.center,g.center) <= h.radius+g.radius for g in holes[:i])):
            raise ValueError("disjoint positive circular bores required")
        center = o + u*h.center[0] + v*h.center[1]
        mid = s.common(Part.makeLine(center,center-n*depth_mm))
        cut = s.common(Part.makeCylinder(h.radius,depth_mm,center,-n))
        if (len(mid.Edges)!=1 or len(cut.Solids)!=1 or cut.Volume <= 1e-7
                or any((e.Point-center).Length<1e-5 or (e.Point-(center-n*depth_mm)).Length<1e-5 for e in mid.Vertexes)):
            raise ValueError("bore must cross one web with clear air at both ends")
        expected += cut.Volume
    prev = body.Tip
    sk = body.newObject("Sketcher::SketchObject","ProfileBoreCenters")
    sk.Placement = A.Placement(o,A.Rotation(u,v,n,"ZXY"))
    for circle in holes:
        sk.addGeometry(Part.Circle(A.Vector(*circle.center,0.),A.Vector(0,0,1),circle.radius),False)
    doc.recompute()
    return _pocket(doc,body,name="ProfileBores",profile=sk,previous=prev,depth=depth_mm,expected_volume=expected)


def mill_wall_openings(doc, body, *, name: str, plane: Plane,
                       outlines: tuple[Loop, ...], depth_mm: float, wall_mm: float):
    """Mill disjoint openings through a single known flat wall of a profile."""
    from .modeling import validate_loop

    A, Part = _imports()
    if (not name.isidentifier() or not outlines or doc.getObject(name) or doc.getObject(name+"Profile")
            or not all(map(isfinite,(depth_mm,wall_mm,*plane.origin,*plane.u,*plane.v,*plane.normal)))
            or not 0 < wall_mm <= depth_mm):
        raise ValueError("one uniquely named opening pattern and sourced wall depth required")
    V = A.Vector
    u,v,n = (V(*t) for t in (plane.u,plane.v,plane.normal))
    if any(abs(k.Length-1.)>1e-8 for k in (u,v,n)) or (u.cross(v)-n).Length>1e-8:
        raise ValueError("right-handed unit support required")
    place = A.Placement(V(*plane.origin), A.Rotation(u,v,n,"ZXY"))
    shape = _closed(body)
    from .parallel_returns import _reference_wires
    expected = 0.
    cutters = []
    for loop in outlines:
        validate_loop(loop)
        (wire,) = _reference_wires(Figure(loop))
        section = Part.Face(wire)
        section.Placement = place.multiply(section.Placement)
        tool = section.extrude(-depth_mm*n)
        if any(tool.common(closed).Volume>1e-7 for closed in cutters):
            raise ValueError("overlapping openings")
        actual=shape.common(tool)
        one = section.Area*wall_mm
        if len(actual.Solids)!=1 or abs(actual.Volume-one)>1e-4:
            raise ValueError("opening must engage exactly one wall of declared thickness")
        expected += one
        cutters.append(tool)
    previous = body.Tip
    from .modeling import Line, Arc
    sk = body.newObject("Sketcher::SketchObject",name+"Profile")
    sk.Placement = place
    for ring in outlines:
        for e in ring:
            if isinstance(e,Line):
                geometry=Part.LineSegment(V(*e.start,0.),V(*e.end,0.))
            elif isinstance(e,Arc):
                geometry=Part.Arc(V(*e.start,0.),V(*e.middle,0.),V(*e.end,0.))
            else:
                raise ValueError("unexpected outline segment")
            sk.addGeometry(geometry,False)
    doc.recompute()
    return _pocket(doc,body,name=name,profile=sk,previous=previous,depth=depth_mm,expected_volume=expected)
