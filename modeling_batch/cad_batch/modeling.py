"""Small typed recipe API. All lengths are in millimetres."""
from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Literal

type Point2 = tuple[float, float]
type Vector3 = tuple[float, float, float]

@dataclass(frozen=True, slots=True)
class Line:
    start: Point2
    end: Point2

@dataclass(frozen=True, slots=True)
class Arc:
    start: Point2
    middle: Point2
    end: Point2

@dataclass(frozen=True, slots=True)
class Circle:
    center: Point2
    radius: float

type Segment = Line | Arc
type Loop = tuple[Segment, ...]

@dataclass(frozen=True, slots=True)
class Source:
    drawing_code: str
    revision: str
    provenance: str
    material: str
    notes: str = ""

@dataclass(frozen=True, slots=True)
class Figure:
    outer: Loop
    cutouts: tuple[Loop, ...] = ()
    holes: tuple[Circle, ...] = ()

@dataclass(frozen=True, slots=True)
class Sheet:
    source: Source
    thickness: float
    contour: Figure

@dataclass(frozen=True, slots=True)
class Plane:
    origin: Vector3 = (0., 0., 0.)
    u: Vector3 = (1., 0., 0.)
    v: Vector3 = (0., 1., 0.)
    normal: Vector3 = (0., 0., 1.)

@dataclass(frozen=True, slots=True)
class Step:
    name: str
    plane: Plane
    depth: float
    figure: Figure
    mode: Literal["pad", "pocket"] = "pad"
    reversed: bool = False

@dataclass(frozen=True, slots=True)
class FlatCheck:
    face: str
    k_factor: float
    basis: str
    flat_bounds: tuple[float, float]
    flat_area: float
    flat_perimeter: float
    bend_count: int

@dataclass(frozen=True, slots=True)
class FoldedSheet:
    source: Source
    steps: tuple[Step, ...]
    flat: FlatCheck

type Recipe = Sheet | FoldedSheet

def polygon(points: tuple[Point2, ...]) -> Loop:
    if len(points) < 3:
        raise ValueError("polygon needs three points")
    return tuple(Line(a, b) for a,b in zip(points, points[1:]+points[:1], strict=True))

def validate_loop(loop: Loop, tolerance: float = 1e-6) -> None:
    if len(loop) < 2:
        raise ValueError("loop missing edges")
    for u,v in zip(loop, loop[1:]+loop[:1], strict=True):
        if not all(isfinite(x) for x in (*u.start,*u.end,*v.start)):
            raise ValueError("non-finite geometry")
        if max(abs(a-b) for a,b in zip(u.end,v.start,strict=True)) > tolerance:
            raise ValueError(f"profile gap: {u.end} -> {v.start}")
        if u.start == u.end:
            raise ValueError("zero-length edge")
        if isinstance(u,Arc) and (not all(isfinite(c) for c in u.middle) or u.middle in (u.start,u.end)):
            raise ValueError("invalid arc point")

def validate_figure(figure: Figure) -> None:
    for loop in (figure.outer,*figure.cutouts):
        validate_loop(loop)
    if any(h.radius <= 0 or not all(map(isfinite,(*h.center,h.radius))) for h in figure.holes):
        raise ValueError("invalid hole")

def _imports():
    import FreeCAD as A, Part
    return A,Part

def _sketch(body,name,figure,plane=Plane()):
    A,Part=_imports();V=A.Vector
    validate_figure(figure)
    s=body.newObject("Sketcher::SketchObject",name)
    s.Placement=A.Placement(V(*plane.origin),A.Rotation(V(*plane.u),V(*plane.v),V(*plane.normal),"ZXY"))
    vec=lambda p:V(*p,0)
    for loop in (figure.outer,*figure.cutouts):
        for edge in loop:
            match edge:
                case Line(a,b):g=Part.LineSegment(vec(a),vec(b))
                case Arc(a,m,b):g=Part.Arc(vec(a),vec(m),vec(b))
            s.addGeometry(g,False)
    for hole in figure.holes:
        s.addGeometry(Part.Circle(vec(hole.center),V(0,0,1),hole.radius),False)
    return s

def _closed(body):
    s=body.Shape
    if s.isNull() or not s.isValid() or not s.isClosed() or len(s.Solids)!=1:
        raise ValueError("native model is not exactly one valid closed solid")
    return s

def _fold_gate(body, check):
    from SheetMetalNewUnfolder import BendAllowanceCalculator, unfold
    _,Part=_imports()
    if not check.basis.strip():
        raise ValueError("missing source for bend allowance")
    shape=_closed(body)
    e,bends=unfold(shape,int(check.face.removeprefix("Face"))-1,
                   BendAllowanceCalculator.from_single_value(check.k_factor,"ansi"))
    wires=[Part.Wire(p) for p in Part.sortEdges(e)]
    if len(bends)!=check.bend_count or not wires or not all(w.isClosed() for w in wires):
        raise ValueError("unexpected bends or open development")
    # These families accept one exterior with explicit, nested subtractive loops only.
    areas=sorted(Part.Face(w).Area for w in wires)
    area=areas[-1]-sum(areas[:-1])
    perimeter=sum(w.Length for w in wires)
    if abs(area-check.flat_area)>.02 or abs(perimeter-check.flat_perimeter)>.02:
        raise ValueError(f"development does not match source: area={area}, perimeter={perimeter}")

def make_model(recipe: Recipe, output: Path):
    A,_=_imports()
    if not all(x.strip() for x in (recipe.source.drawing_code, recipe.source.revision, recipe.source.provenance)):
        raise ValueError("a controlled drawing code, revision and geometry provenance are required")
    output=Path(output)
    if output.suffix!=".FCStd" or output.exists():
        raise ValueError("use a new FCStd path; batch tools never overwrite")
    if isinstance(recipe,FoldedSheet) and not recipe.steps:
        raise ValueError("empty folded recipe")
    doc=A.newDocument("NativeSheet")
    try:
        body=doc.addObject("PartDesign::Body","Body")
        body.Label=recipe.source.drawing_code
        for p,value in dict(DrawingCode=recipe.source.drawing_code,Revision=recipe.source.revision,Provenance=recipe.source.provenance,Material=recipe.source.material,Notes=recipe.source.notes).items():
            body.addProperty("App::PropertyString",p,"Drawing");setattr(body,p,value)
        match recipe:
            case Sheet(_, t, figure):
                if not isfinite(t) or t<=0:
                    raise ValueError("invalid thickness")
                from SheetMetalBaseCmd import SMBaseBend
                s=_sketch(body,"FlatCutProfile",figure)
                doc.recompute()
                obj=body.newObject("PartDesign::FeaturePython","SheetMetalBase")
                SMBaseBend(obj,s);obj.Thickness=t
                doc.recompute();s.Visibility=False
            case FoldedSheet(_, steps, check):
                from SheetMetalUnfoldCmd import SMUnfold
                for step in steps:
                    if step.mode not in ("pad", "pocket") or not step.name.isidentifier():
                        raise ValueError("invalid named CAD operation")
                    if not isfinite(step.depth) or step.depth<=0:
                        raise ValueError("invalid operation depth")
                    tip=body.Tip;s=_sketch(body,step.name+"Profile",step.figure,step.plane)
                    doc.recompute()
                    p=body.newObject("PartDesign::"+("Pad" if step.mode=="pad" else "Pocket"),step.name)
                    p.Profile=s;p.Length=step.depth;p.Reversed=step.reversed;p.Refine=True
                    doc.recompute();_closed(body);s.Visibility=False
                    if tip:tip.Visibility=False
                _fold_gate(body,check)
                flat=doc.addObject("Part::FeaturePython","SheetMetalUnfold")
                SMUnfold(flat,body,[check.face]);flat.KFactorStandard="ansi";flat.KFactor=check.k_factor
                flat.addProperty("App::PropertyString","BendAllowanceBasis","Drawing").BendAllowanceBasis=check.basis
                doc.recompute()
                if flat.Shape.isNull() or not flat.Shape.isValid():
                    raise ValueError("invalid native development")
                bb=flat.Shape.optimalBoundingBox(False,False)
                x=sorted((bb.XLength,bb.YLength,bb.ZLength))[1:]
                if any(abs(a-b)>.02 for a,b in zip(x,sorted(check.flat_bounds),strict=True)):
                    raise ValueError("development bounds do not match drawing")
                flat.Visibility=False
        volume=_closed(body).Volume
        output.parent.mkdir(parents=True,exist_ok=True)
        doc.recompute();doc.saveAs(str(output))
        return volume
    finally:
        A.closeDocument(doc.Name)
