"""A bounded two-fold family: parallel 90-degree returns from a developed blank."""
from dataclasses import dataclass
from math import isfinite, pi
from .modeling import Figure, _closed, _sketch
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


def add_parallel_returns(doc, body, blank: Figure, spec: ParallelReturns, proof: DevelopmentProof):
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
    linked=doc.addObject("Part::FeaturePython","SheetMetalUnfold")
    SMUnfold(linked,body,[f"Face{web[0]+1}"])
    linked.KFactorStandard="ansi"
    linked.KFactor=k
    doc.recompute()
    if linked.Shape.isNull() or not linked.Shape.isValid():
        raise ValueError("associative development failed")
    linked.Visibility=False
    return linked
