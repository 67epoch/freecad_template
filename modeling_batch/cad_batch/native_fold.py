"""Native Fold Wall for already-developed blanks with one confirmed straight bend."""
from dataclasses import dataclass
from math import isfinite, dist
from typing import Literal

from .modeling import Point2, Vector3, _closed


@dataclass(frozen=True, slots=True, kw_only=True)
class FoldLine:
    name: str
    ends: tuple[Point2, Point2]
    inner_radius_mm: float
    angle_deg: float
    k_ansi: float
    basis: str
    position: Literal["middle", "forward", "backward"]
    move_other_side: bool
    reverse_normal: bool


def fold_on_blank_top(doc, body, spec: FoldLine):
    """Locate the top skin intersected by the drawing's straight bend line."""
    return _fold(doc, body, spec, None)


@dataclass(frozen=True, slots=True, kw_only=True)
class SupportPlane:
    origin: Vector3
    x: Vector3
    y: Vector3
    outward_normal: Vector3


def fold_on_plane(doc, body, spec: FoldLine, plane: SupportPlane):
    """Use a dimensioned supporting plane; line coordinates are in that plane."""
    return _fold(doc, body, spec, plane)


def _fold(doc, body, spec: FoldLine, plane: SupportPlane | None):
    import FreeCAD as A
    import Part
    from SheetMetalFoldCmd import SMFoldWall

    if (not spec.name.isidentifier() or doc.getObject(spec.name)
            or not spec.basis.strip() or spec.position not in ("middle","forward","backward")
            or not all(map(isfinite, (*spec.ends[0],*spec.ends[1],spec.inner_radius_mm,spec.angle_deg,spec.k_ansi)))
            or not 0<spec.angle_deg<180 or not 0<=spec.k_ansi<=1 or spec.inner_radius_mm<=0
            or dist(*spec.ends)<=1e-5 or type(spec.move_other_side) is not bool or type(spec.reverse_normal) is not bool):
        raise ValueError("controlled radius, angle, line, placement and K basis required")
    base=body.Tip
    if plane is None:
        normal=A.Vector(0,0,1); rotation=A.Rotation()
    else:
        if not all(map(isfinite,(*plane.origin,*plane.x,*plane.y,*plane.outward_normal))):
            raise ValueError("finite, orthonormal support frame required")
        u,v,normal=(A.Vector(*n) for n in (plane.x,plane.y,plane.outward_normal))
        if any(abs(vec.Length-1)>1e-8 for vec in (u,v,normal)) or (u.cross(v)-normal).Length>1e-8:
            raise ValueError("right-handed support frame required")
        rotation=A.Rotation(u,v,normal,"ZXY")
    line=Part.LineSegment(*(A.Vector(*p,0.) for p in spec.ends))
    matches=[]
    for i,face in enumerate(_closed(body).Faces,1):
        if not isinstance(face.Surface,Part.Plane) or (face.normalAt(0,0)-normal).Length>1e-8:
            continue
        origin=A.Vector(0,0,face.CenterOfMass.z) if plane is None else A.Vector(*plane.origin)
        if abs((face.CenterOfMass-origin).dot(normal))>1e-5:
            continue
        placement=A.Placement(origin,rotation)
        e=Part.makeLine(*(placement.multVec(A.Vector(*p,0.)) for p in spec.ends))
        hit=face.common(e)
        if len(hit.Edges)==1 and hit.Length>1e-5 and all(Part.Vertex(v.Point).distToShape(face)[0] >= .01 for v in e.Vertexes):
            matches.append((i,placement))
    if len(matches)!=1:
        raise ValueError(f"bend line must overhang and resolve to one continuous support face, found {len(matches)}")
    i,placement=matches[0]
    sk=body.newObject("Sketcher::SketchObject",spec.name+"Reference")
    sk.Placement=placement
    sk.addGeometry(line,False);doc.recompute()
    obj=body.newObject("PartDesign::FeaturePython",spec.name)
    try:
        SMFoldWall(obj,base,[f"Face{i}"],sk)
        obj.radius=spec.inner_radius_mm;obj.angle=spec.angle_deg;obj.kfactor=spec.k_ansi
        obj.Position=spec.position;obj.invertbend=spec.move_other_side;obj.invert=spec.reverse_normal;obj.unfold=False
        obj.addProperty("App::PropertyString","BendAllowanceBasis","Drawing").BendAllowanceBasis=spec.basis
        doc.recompute();_closed(body)
        if body.Tip != obj or obj.Shape.isNull() or not obj.Shape.isValid():
            raise ValueError("native Fold Wall failed")
    except Exception:
        doc.removeObject(obj.Name);doc.removeObject(sk.Name);body.Tip=base;base.Visibility=True;doc.recompute()
        raise
    sk.Visibility=False;base.Visibility=False
    return obj
