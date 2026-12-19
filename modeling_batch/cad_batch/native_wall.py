"""Native Add Wall adapter for full straight edges. Not a release gate."""
from __future__ import annotations

from dataclasses import dataclass
from math import dist, isfinite
from typing import Literal

from .modeling import Vector3, _closed

type LengthRule = Literal["Leg", "Outer Sharp", "Inner Sharp", "Tangential"]
type BendPosition = Literal["Material Outside", "Material Inside", "Thickness Outside"]


@dataclass(frozen=True, slots=True, kw_only=True)
class Wall:
    name: str
    side_vertices: tuple[Vector3, Vector3, Vector3, Vector3]
    angle_deg: float
    inner_radius_mm: float
    length_mm: float
    length_rule: LengthRule
    position: BendPosition
    invert: bool


def select_side_face(shape, vertices: tuple[Vector3, ...], *, tolerance_mm: float = 1e-5) -> str:
    """Match a planar thickness face from its four drawing-derived vertices."""
    import Part

    if (not isfinite(tolerance_mm) or tolerance_mm <= 0 or len(vertices)!=4
            or any(len(p)!=3 or not all(map(isfinite,p)) for p in vertices)
            or any(dist(a,b)<=tolerance_mm for i,a in enumerate(vertices) for b in vertices[i+1:])):
        raise ValueError("four distinct side-face vertices and a positive tolerance are required")
    matches = []
    for i, face in enumerate(shape.Faces, 1):
        if not isinstance(face.Surface, Part.Plane) or len(face.Vertexes) != 4:
            continue
        pts = [tuple(v.Point) for v in face.Vertexes]
        if all(sum(dist(a,b)<=tolerance_mm for b in pts)==1 for a in vertices):
            matches.append(f"Face{i}")
    if len(matches)!=1:
        raise ValueError(f"side face must resolve uniquely, found {len(matches)}")
    return matches[0]


def add_wall(doc, body, spec: Wall):
    """Create a touch/recompute-capable SMBendWall with explicit basic settings."""
    from SheetMetalCmd import SMBendWall

    if (not spec.name.isidentifier() or doc.getObject(spec.name)
            or not all(map(isfinite,(spec.angle_deg,spec.inner_radius_mm,spec.length_mm)))
            or not 0 < spec.angle_deg < 180 or min(spec.inner_radius_mm,spec.length_mm)<=0
            or spec.length_rule not in ("Leg","Outer Sharp","Inner Sharp","Tangential")
            or spec.position not in ("Material Outside","Material Inside","Thickness Outside")
            or type(spec.invert) is not bool):
        raise ValueError("invalid basic wall specification")
    tip = body.Tip
    face = select_side_face(_closed(body),spec.side_vertices)
    obj = body.newObject("PartDesign::FeaturePython",spec.name)
    try:
        SMBendWall(obj,tip,[face])
        obj.radius=spec.inner_radius_mm; obj.angle=spec.angle_deg; obj.length=spec.length_mm
        obj.LengthSpec=spec.length_rule; obj.BendType=spec.position; obj.invert=spec.invert
        obj.AutoMiter=False; obj.gap1=0; obj.gap2=0; obj.extend1=0; obj.extend2=0
        obj.reliefw=0; obj.reliefd=0; obj.UseReliefFactor=False
        doc.recompute()
        if body.Tip != obj or obj.Shape.isNull() or not obj.Shape.isValid():
            raise ValueError("native wall failed")
        _closed(body)
    except Exception:
        doc.removeObject(obj.Name); body.Tip=tip; tip.Visibility=True
        doc.recompute()
        raise
    tip.Visibility=False
    return obj


def find_straight_terminal(
    shape, *, axis: str, sign: int, beyond_mm: float, span_axis: str, span_mm: float,
    thickness_mm: float, tolerance_mm: float = 1e-6,
) -> tuple[Vector3, Vector3, Vector3, Vector3]:
    """Resolve a *unique* full-span terminal face to continue a formed flange.

    For a branched edge or ambiguous silhouette the caller must supply a
    separate registration. A terminal is not selected by a mutable face index.
    """
    import Part
    if (axis not in "xyz" or len(axis) != 1 or span_axis not in "xyz" or len(span_axis) != 1
            or axis == span_axis or type(sign) is not int or sign not in (-1,1)
            or not all(isfinite(q) for q in (beyond_mm, span_mm, thickness_mm, tolerance_mm))
            or min(span_mm, thickness_mm, tolerance_mm) <= 0
            or not isfinite(span_mm*thickness_mm)):
        raise ValueError("invalid straight terminal datum")
    found = [
        f for f in shape.Faces if isinstance(f.Surface, Part.Plane)
        and len(f.Vertexes)==4 and getattr(f.CenterOfMass, axis)*sign > beyond_mm
        and abs(f.Area - span_mm*thickness_mm) <= tolerance_mm * max(1, span_mm)
        and abs(getattr(f.BoundBox, span_axis.upper()+"Length")-span_mm) <= tolerance_mm
    ]
    if len(found)!=1:
        raise ValueError(f"expected one full-span flange terminal, found {len(found)}")
    return tuple(tuple(v.Point) for v in found[0].Vertexes)
