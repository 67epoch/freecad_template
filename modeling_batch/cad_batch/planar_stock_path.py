"""Exact cross-section solids along straight/miter and planar circular paths.

This geometry helper does not authorize welds, release parts, infer bends,
or decide a manufactured process. Section XY axes map to radial/stock width
and height; section origin must be in the supplied stock coordinate frame.
"""
from __future__ import annotations

from math import cos, degrees, hypot, isfinite, sin


def _face_closed(shape):
    if (shape.isNull() or not shape.isValid() or not shape.isClosed()
            or len(shape.Solids) != 1 or shape.Volume <= 0):
        raise ValueError("path does not yield a single valid closed stock solid")
    return shape


def _place(face, point, width):
    import FreeCAD as A

    if not face.isValid() or len(face.Faces) != 1 or face.Area <= 0:
        raise ValueError("expected one valid planar cut section")
    bb = face.optimalBoundingBox(False, False)
    if max(abs(bb.ZMin), abs(bb.ZMax)) > 1e-7:
        raise ValueError("stock cross-section requires the local XY plane")
    direction = A.Vector(width.x, width.y, 0)
    direction.normalize()
    up = A.Vector(0, 0, 1)
    rot = A.Rotation(direction, up, direction.cross(up), "ZXY")
    result = face.copy()
    result.Placement = A.Placement(point, rot).multiply(result.Placement)
    return result


def _unit(xy):
    import FreeCAD as A
    x, y = xy
    length = hypot(x, y)
    if not isfinite(length) or length <= 1e-8:
        raise ValueError("invalid in-plane direction")
    return A.Vector(x / length, y / length, 0)


def straight_miter_piece(face, start, end, *, start_normal=None, end_normal=None):
    """Return prismatic stock clipped by the supplied two end planes.

    Coordinates are millimetres. End normals point in the run direction; the
    kept side is after the first plane and before the second. If both omitted,
    both ends are square. No trimming is inferred from neighbouring solids.
    """
    import FreeCAD as A, Part

    if not all(map(isfinite, (*start, *end))):
        raise ValueError("finite coordinates required")
    a, b = A.Vector(*start, 0), A.Vector(*end, 0)
    tangent = _unit((b.x-a.x, b.y-a.y))
    width = A.Vector(-tangent.y, tangent.x, 0)
    normals = tuple(_unit(n) if n is not None else tangent for n in (start_normal, end_normal))
    if min(n.dot(tangent) for n in normals) < 0.5:
        raise ValueError("miter normals must face along the run within sixty degrees")
    if start_normal is None and end_normal is None:
        return _face_closed(_place(face, a, width).extrude(b-a))
    box = face.optimalBoundingBox(False, False)
    stock = max(abs(box.XMin), abs(box.XMax), abs(box.YMin), abs(box.YMax), 1)
    margin = 4 * stock + 1
    span = 4 * ((b-a).Length + margin)
    solid = _place(face, a-tangent*margin, width).extrude(b-a+tangent*(2*margin))
    up = A.Vector(0, 0, 1)
    for location, direction in ((a, -normals[0]), (b, normals[1])):
        side = up.cross(direction)
        corners = [location+side*(x*span)+up*(y*span)
                   for x,y in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
        trim = Part.Face(Part.makePolygon(corners)).extrude(direction*span)
        solid = solid.cut(trim)
    return _face_closed(solid)


def circular_piece(face, center, radius_mm, start_rad, sweep_rad):
    """Return angularly bounded stock swept by exact rotation (radians)."""
    import FreeCAD as A

    if (not all(map(isfinite, (*center, radius_mm, start_rad, sweep_rad)))
            or not 0 < abs(degrees(sweep_rad)) < 180 or radius_mm <= 0):
        raise ValueError("positive radius and a directed sweep smaller than 180 degrees required")
    radial = A.Vector(cos(start_rad), sin(start_rad), 0)
    axis = A.Vector(*center, 0)
    bb = face.optimalBoundingBox(False, False)
    if radius_mm+bb.XMin <= 1e-7:
        raise ValueError("cross-section reaches the bend axis")
    section = _place(face, axis+radial*radius_mm, radial)
    return _face_closed(section.revolve(axis, A.Vector(0,0,1 if sweep_rad>0 else -1),
                                        abs(degrees(sweep_rad))))
