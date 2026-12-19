"""Composable native fold programs with explicit source geometry and release proofs."""
from dataclasses import dataclass
from math import isfinite
from .modeling import Figure,Vector3,_closed,_sketch
from .native_fold import FoldLine,SupportPlane,fold_on_blank_top,fold_on_plane


@dataclass(frozen=True,slots=True,kw_only=True)
class Bend:
    fold: FoldLine
    support: SupportPlane | None = None


@dataclass(frozen=True,slots=True,kw_only=True)
class DevelopmentDatum:
    normal: Vector3
    smallest_area_mm2: float
    k_ansi: float
    expected_loops: int
    expected_area_mm2: float
    expected_perimeter_mm: float


def apply_fold_program(doc,body,*,blank:Figure,thickness_mm:float,bends:tuple[Bend,...],
                       formed_mm:tuple[float,float,float],datum:DevelopmentDatum):
    """Attach source blank, folds and a linked unfold to a new caller-owned body.

    The caller controls order and direction. If validation fails, discard the
    build document. The original outline registration is a separate release test.
    """
    import FreeCAD as A,Part
    from SheetMetalBaseCmd import SMBaseBend
    from SheetMetalNewUnfolder import BendAllowanceCalculator,unfold
    from SheetMetalUnfoldCmd import SMUnfold

    if (body.Tip is not None or not bends or doc.getObject("SheetMetalUnfold")
            or len({b.fold.name for b in bends})!=len(bends)
            or any(not isfinite(v) or v<=0 for v in (thickness_mm,*formed_mm,datum.smallest_area_mm2,
                datum.expected_area_mm2,datum.expected_perimeter_mm))
            or not isfinite(datum.k_ansi) or not 0<=datum.k_ansi<=1
            or datum.expected_loops!=1+len(blank.cutouts)+len(blank.holes)):
        raise ValueError("a new body and explicit source-backed geometry and unfolding proof are required")
    normal=A.Vector(*datum.normal)
    if not isfinite(normal.Length) or abs(normal.Length-1)>1e-8:
        raise ValueError("a unit development normal is required")
    # This program has one demonstrated K-factor per part. Do not silently
    # collapse jobs with distinct process factors to one unfold factor.
    if any(abs(b.fold.k_ansi-datum.k_ansi)>1e-8 for b in bends):
        raise ValueError("this builder does not support different K-factors per bend")
    base_sketch=_sketch(body,"BlankProfile",blank)
    doc.recompute()
    base=body.newObject("PartDesign::FeaturePython","SheetMetalBase")
    SMBaseBend(base,base_sketch)
    base.Thickness=thickness_mm
    doc.recompute()
    base_sketch.Visibility=False
    for step in bends:
        if step.support is None:
            fold_on_blank_top(doc,body,step.fold)
        else:
            fold_on_plane(doc,body,step.fold,step.support)
    sh=_closed(body)
    bb=sh.optimalBoundingBox(False,False)
    if any(abs(a-b)>.002 for a,b in zip((bb.XLength,bb.YLength,bb.ZLength),formed_mm,strict=True)):
        raise ValueError("formed envelope differs from the drawing")
    matches=[i for i,f in enumerate(sh.Faces)
             if isinstance(f.Surface,Part.Plane) and (f.normalAt(0,0)-normal).Length<1e-8
             and f.Area>datum.smallest_area_mm2]
    if len(matches)!=1:
        raise ValueError("development datum does not identify exactly one face")
    index=matches[0]
    edges,detected=unfold(sh,index,BendAllowanceCalculator.from_single_value(datum.k_ansi,"ansi"))
    wires=[Part.Wire(ring) for ring in Part.sortEdges(edges)]
    if len(detected)!=len(bends) or len(wires)!=datum.expected_loops or any(not w.isClosed() or not w.isValid() for w in wires):
        raise ValueError("invalid development loops or bend count")
    areas=sorted(Part.Face(w).Area for w in wires)
    if (abs(areas[-1]-sum(areas[:-1])-datum.expected_area_mm2)>.002 or
            abs(sum(w.Length for w in wires)-datum.expected_perimeter_mm)>.002):
        raise ValueError("development area or perimeter differs from the drawing")
    link=doc.addObject("Part::FeaturePython","SheetMetalUnfold")
    SMUnfold(link,body,[f"Face{index+1}"])
    link.KFactorStandard="ansi"
    link.KFactor=datum.k_ansi
    doc.recompute()
    if link.Shape.isNull() or not link.Shape.isValid():
        raise ValueError("invalid associative unfold")
    link.Visibility=False
    return link
