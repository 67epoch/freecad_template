"""Native Fold Wall for already-developed blanks with one confirmed straight bend."""
from dataclasses import dataclass
from math import isfinite, dist
from typing import Literal

from .modeling import Point2, _closed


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
    """Locate the unique top skin; caller confirms the line extends past the blank."""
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
    candidate=[(i,f) for i,f in enumerate(_closed(body).Faces,1)
               if isinstance(f.Surface,Part.Plane) and f.normalAt(0,0).z>1-1e-9]
    if len(candidate)!=1:
        raise ValueError("single unambiguous top skin required")
    i,face=candidate[0]
    line=Part.LineSegment(*(A.Vector(*p,0.) for p in spec.ends))
    edge=line.toShape(); edge.translate(A.Vector(0,0,face.CenterOfMass.z))
    hit=face.common(edge)
    if len(hit.Edges)!=1 or hit.Length<=0:
        raise ValueError("bend line must traverse a single continuous sheet cross-section")
    if any(Part.Vertex(v.Point).distToShape(face)[0] < .01 for v in edge.Vertexes):
        raise ValueError("bend line must overhang both ends")
    sk=body.newObject("Sketcher::SketchObject",spec.name+"Reference")
    sk.Placement.Base=A.Vector(0,0,face.CenterOfMass.z)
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
