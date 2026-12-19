"""A bounded two-fold family: parallel 90-degree returns from a developed blank."""
from dataclasses import dataclass
from math import isfinite, pi
from .flat_compare import compare_developments
from .modeling import Arc, Figure, Line, Source, _closed, _sketch, validate_figure
from .native_fold import FoldLine, fold_on_blank_top


@dataclass(frozen=True, slots=True, kw_only=True)
class ParallelReturns:
    blank_mm: tuple[float, float]
    bend_centers_x_mm: tuple[float, float]
    formed_mm: tuple[float, float, float]
    thickness_mm: float
    inner_radius_mm: float
    allowance_source: str

    def k_ansi(self) -> float:
        width, length = self.blank_mm
        left, right = self.bend_centers_x_mm
        envelope, span, height = self.formed_mm
        thickness, radius = self.thickness_mm, self.inner_radius_mm
        if (not all(map(isfinite, (width, length, left, right, envelope, span, height, thickness, radius)))
                or not self.allowance_source.strip() or thickness <= 0 or radius <= 0
                or not 0 < left < right < width or length <= 0 or abs(length-span)>1e-5):
            raise ValueError("explicit blank, bends, formed envelope and source are required")
        straight_web = envelope-2*(radius+thickness)
        allowance = right-left-straight_web
        k = (allowance/(pi/2)-radius)/thickness
        if not 0 <= k <= 1 or not 0 < allowance/2 < min(left,width-right) or straight_web <= 0:
            raise ValueError("formed web and blank do not give a physical bend allowance")
        if max(abs(run-allowance/2+radius+thickness-height) for run in (left,width-right)) > .002:
            raise ValueError("equal 90-degree return heights must agree with the developed blank")
        return k


@dataclass(frozen=True, slots=True, kw_only=True)
class DevelopmentProof:
    area_mm2: float
    perimeter_mm: float
    closed_loops: int


def _reference_wires(figure: Figure):
    import FreeCAD as A, Part
    validate_figure(figure)
    def point(xy):
        return A.Vector(*xy, 0)
    def edge(segment):
        match segment:
            case Line(start, end):
                return Part.makeLine(point(start), point(end))
            case Arc(start, mid, end):
                return Part.Arc(point(start), point(mid), point(end)).toShape()
    loops = [Part.Wire([edge(e) for e in loop]) for loop in (figure.outer, *figure.cutouts)]
    loops.extend(Part.Wire([Part.makeCircle(h.radius, point(h.center))]) for h in figure.holes)
    return loops


@dataclass(frozen=True, slots=True, kw_only=True)
class ParallelReturnRecipe:
    source: Source
    blank: Figure
    spec: ParallelReturns
    proof: DevelopmentProof
    reference_blank: Figure


def add_parallel_returns(doc, body, blank: Figure, spec: ParallelReturns, proof: DevelopmentProof,
                         *, reference_blank: Figure | None = None):
    """Build both native folds and an associative development; caller owns the document."""
    from SheetMetalBaseCmd import SMBaseBend
    from SheetMetalNewUnfolder import BendAllowanceCalculator, unfold
    from SheetMetalUnfoldCmd import SMUnfold
    import Part

    if body.Tip is not None or doc.getObject("SheetMetalUnfold"):
        raise ValueError("a new body and unique development are required")
    k = spec.k_ansi()
    if (proof.closed_loops != 1+len(blank.holes)+len(blank.cutouts)
            or not all(isfinite(x) and x>0 for x in (proof.area_mm2, proof.perimeter_mm))):
        raise ValueError("the source development needs explicit valid area, perimeter and loop count")
    _, length = spec.blank_mm
    sketch = _sketch(body, "BlankProfile", blank)
    doc.recompute()
    base = body.newObject("PartDesign::FeaturePython", "SheetMetalBase")
    SMBaseBend(base, sketch)
    base.Thickness = spec.thickness_mm
    doc.recompute()
    sketch.Visibility = False
    base_box = _closed(body).optimalBoundingBox(False,False)
    if (abs(base_box.XMin)>1e-5 or abs(base_box.YMin)>1e-5
            or max(abs(a-b) for a,b in zip((base_box.XLength,base_box.YLength),spec.blank_mm,strict=True))>.002):
        raise ValueError("blank geometry must match both sourced dimensions and the lower-left datum")
    for i, (x, outside) in enumerate(zip(spec.bend_centers_x_mm,(True,False),strict=True),1):
        fold_on_blank_top(doc,body,FoldLine(name=f"Fold{i}",ends=((x,-1.),(x,length+1.)),
                             inner_radius_mm=spec.inner_radius_mm,angle_deg=90.,
                             k_ansi=k,basis=spec.allowance_source, position="middle",
                             move_other_side=outside,reverse_normal=False))
    solid = _closed(body)
    box = solid.optimalBoundingBox(False,False)
    if max(abs(a-b) for a,b in zip((box.XLength,box.YLength,box.ZLength), spec.formed_mm,strict=True))>.002:
        raise ValueError("folded envelope differs from source")
    web_width=spec.formed_mm[0]-2*(spec.inner_radius_mm+spec.thickness_mm)
    web=[i for i,f in enumerate(solid.Faces)
         if isinstance(f.Surface,Part.Plane) and f.normalAt(0,0).z>.99999
         and abs(f.BoundBox.XLength-web_width)<.002
         and abs(f.BoundBox.YLength-length)<.002]
    if len(web)!=1:
        raise ValueError("cannot locate the unique upward web")
    edges,bends=unfold(solid,web[0],BendAllowanceCalculator.from_single_value(k,"ansi"))
    loops=[Part.Wire(e) for e in Part.sortEdges(edges)]
    if len(bends)!=2 or len(loops)!=proof.closed_loops or not all(w.isClosed() and w.isValid() for w in loops):
        raise ValueError("wrong number of bends or invalid development wires")
    areas=sorted(Part.Face(w).Area for w in loops)
    if (abs(areas[-1]-sum(areas[:-1])-proof.area_mm2)>.002
            or abs(sum(w.Length for w in loops)-proof.perimeter_mm)>.002):
        raise ValueError("developed net area or perimeter differs from source")
    if reference_blank is not None:
        import FreeCAD as A

        reference = _reference_wires(reference_blank)
        delta = compare_developments(reference, _reference_wires(blank))
        if not delta.matches():
            raise ValueError(f"source/reconstructed blank positional mismatch: {delta}")
        z = loops[0].BoundBox.Center.z
        for wire in loops:
            wire.translate(A.Vector(0., 0., -z))
        delta = compare_developments(reference, loops, align_lower_left=True)
        if not delta.matches():
            raise ValueError(f"source/native development positional mismatch: {delta}")
    linked=doc.addObject("Part::FeaturePython","SheetMetalUnfold")
    SMUnfold(linked,body,[f"Face{web[0]+1}"])
    linked.KFactorStandard="ansi"
    linked.KFactor=k
    doc.recompute()
    if linked.Shape.isNull() or not linked.Shape.isValid():
        raise ValueError("associative development failed")
    linked.Visibility=False
    return linked



def build_parallel_returns(recipe: ParallelReturnRecipe, output) -> float:
    """Release a native file only after the saved fold tree recomputes unchanged."""
    from os import link
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import FreeCAD as A

    from .signature import capture

    output = Path(output)
    if output.suffix != ".FCStd" or output.exists():
        raise ValueError("use a new FCStd path")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".cad-", dir=output.parent) as temp:
        staged = Path(temp) / output.name
        doc = A.newDocument("ParallelReturns")
        try:
            body = doc.addObject("PartDesign::Body", "Body")
            body.Label = recipe.source.drawing_code
            for key, value in {
                "DrawingCode": recipe.source.drawing_code, "Revision": recipe.source.revision,
                "Material": recipe.source.material, "Provenance": recipe.source.provenance,
                "Notes": recipe.source.notes, "BendAllowanceBasis": recipe.spec.allowance_source,
                "RecipeFamily": "sheet.folded.parallel_returns.v1",
            }.items():
                body.addProperty("App::PropertyString", key, "Drawing")
                setattr(body, key, value)
            add_parallel_returns(doc, body, recipe.blank, recipe.spec, recipe.proof,
                                 reference_blank=recipe.reference_blank)
            solid = _closed(body)
            before = capture(solid)
            doc.saveAs(str(staged))
        finally:
            A.closeDocument(doc.Name)
        doc = A.openDocument(str(staged))
        try:
            for key in ("SheetMetalBase", "Fold1", "Fold2", "SheetMetalUnfold"):
                doc.getObject(key).touch()
            doc.recompute()
            if capture(_closed(doc.Body)).digest() != before.digest() or not doc.SheetMetalUnfold.Shape.isValid():
                raise ValueError("native rebuild differs on reopen")
        finally:
            A.closeDocument(doc.Name)
        link(staged, output)  # Atomic, fails without overwriting a concurrent delivery.
    return before.volume_mm3
