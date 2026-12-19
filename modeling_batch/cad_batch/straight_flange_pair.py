"""Two full-width native 90-degree walls on opposite edges of a straight web."""
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from pathlib import Path

from .modeling import Arc, Line, Circle, Figure, Loop, Source, _closed, _imports, _sketch, polygon
from .native_wall import Wall, add_wall


@dataclass(frozen=True, slots=True, kw_only=True)
class Flange:
    radius_mm: float
    straight_mm: float
    inverted: bool = False

    def __post_init__(self):
        if (not all(isfinite(v) and v > 0 for v in (self.radius_mm, self.straight_mm))
                or type(self.inverted) is not bool):
            raise ValueError("positive inner radius and straight leg, explicit bend direction required")


@dataclass(frozen=True, slots=True, kw_only=True)
class StraightFlangePair:
    source: Source
    straight_web_mm: float
    seam_mm: float
    thickness_mm: float
    left: Flange
    right: Flange
    web_cutouts: tuple[Loop, ...] = ()
    web_holes: tuple[Circle, ...] = ()

    def __post_init__(self):
        if not all(isfinite(v) and v > 0 for v in
                   (self.straight_web_mm, self.seam_mm, self.thickness_mm)):
            raise ValueError("positive between-tangency web, length and thickness required")


def _validate_web_openings(spec: StraightFlangePair, A, Part) -> None:
    v=lambda p: A.Vector(*p,0)
    faces=[]
    for loop in spec.web_cutouts:
        es=[Part.makeLine(v(e.start),v(e.end)) if isinstance(e,Line)
            else Part.Arc(v(e.start),v(e.middle),v(e.end)).toShape() for e in loop]
        faces.append(Part.Face(Part.Wire(es)))
    for c in spec.web_holes:
        faces.append(Part.Face(Part.Wire([Part.makeCircle(c.radius,v(c.center))])))
    for f in faces:
        box=f.optimalBoundingBox(False,False)
        if (not f.isValid() or f.Area<=0 or box.XMin<=1e-6 or box.YMin<=1e-6
                or box.XMax>=spec.straight_web_mm-1e-6 or box.YMax>=spec.seam_mm-1e-6):
            raise ValueError("each cutout must remain strictly within the straight web")
    if any(a.distToShape(b)[0]<=1e-6 for a,b in combinations(faces,2)):
        raise ValueError("web cutouts overlap or touch")


def make_flange_pair(spec: StraightFlangePair, output: Path) -> float:
    """Write native formed geometry, never infer a production bend allowance.

    Web dimensions exclude curved material; each leg is measured from its
    tangency to its end. Optional cutouts must lie inside the flat web; angled bend axes and intersecting folds are not supported.
    """
    p = Path(output)
    if p.suffix != ".FCStd" or p.exists():
        raise ValueError("a new FCStd path is required")
    if not all(x.strip() for x in (spec.source.drawing_code, spec.source.revision,
                                  spec.source.provenance, spec.source.material)):
        raise ValueError("source identity and material are required")
    A, Part = _imports()
    _validate_web_openings(spec, A, Part)
    from SheetMetalBaseCmd import SMBaseBend

    width, seam, t = spec.straight_web_mm, spec.seam_mm, spec.thickness_mm
    doc = A.newDocument("FlangePair")
    try:
        body = doc.addObject("PartDesign::Body", "Body")
        body.Label = spec.source.drawing_code
        for k, v in (("DrawingCode", spec.source.drawing_code), ("Revision", spec.source.revision),
                     ("Provenance", spec.source.provenance), ("Material", spec.source.material),
                     ("Notes", spec.source.notes), ("Development", "Unreleased: bend allowance not specified")):
            body.addProperty("App::PropertyString", k, "Drawing")
            setattr(body, k, v)
        sketch = _sketch(body, "WebProfile", Figure(polygon(((0, 0), (width, 0), (width, seam), (0, seam))), spec.web_cutouts, spec.web_holes))
        doc.recompute()
        base = body.newObject("PartDesign::FeaturePython", "SheetMetalBase")
        SMBaseBend(base, sketch)
        base.Thickness = t
        doc.recompute()
        sketch.Visibility = False
        z0, z1 = sorted({v.Point.z for v in _closed(body).Vertexes})
        for side, x, leg in (("Left", 0., spec.left), ("Right", width, spec.right)):
            add_wall(doc, body, Wall(
                name=f"{side}Flange", side_vertices=((x, 0., z0), (x, seam, z0), (x, 0., z1), (x, seam, z1)),
                angle_deg=90., inner_radius_mm=leg.radius_mm, length_mm=leg.straight_mm + leg.radius_mm + t,
                length_rule="Tangential", position="Material Outside", invert=leg.inverted))
        vol = _closed(body).Volume
        doc.recompute()
        doc.saveAs(str(p))
        return vol
    finally:
        A.closeDocument(doc.Name)
