"""Compare two coplanar cut blanks rather than only area or bounding dimensions."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class FlatDelta:
    missing_mm2: float
    additional_mm2: float
    perimeter_delta_mm: float
    outer_size_delta_mm: tuple[float, float]

    def matches(self, *, area_tol_mm2=0.002, length_tol_mm=0.002) -> bool:
        if not all(isfinite(x) and x>=0 for x in (area_tol_mm2,length_tol_mm)):
            raise ValueError("finite and nonnegative validation tolerances required")
        return (max(self.missing_mm2,self.additional_mm2)<=area_tol_mm2
                and abs(self.perimeter_delta_mm)<=length_tol_mm
                and max(map(abs,self.outer_size_delta_mm))<=length_tol_mm)


def _surface(wires, *, translate):
    import FreeCAD as A, Part
    ws=tuple(wires)
    if not ws or any(not w.isClosed() or not w.isValid() for w in ws):
        raise ValueError("closed valid flat wires required, without automatic bridging")
    # Compare in a supplied common XY orientation. No rotation, reflection, scaling,
    # or change of units is inferred here.
    for w in ws:
        bb=w.optimalBoundingBox(False,False)
        if abs(bb.ZMin)>1e-6 or abs(bb.ZMax)>1e-6:
            raise ValueError("wire must already be in the shared XY development frame")
    fs=sorted((Part.Face(w) for w in ws),key=lambda f:f.Area,reverse=True)
    outside,*holes=fs
    if any(not f.isValid() or f.Area<=1e-9 for f in fs):
        raise ValueError("invalid flat loop")
    result=outside
    for hole in holes:
        if abs(result.common(hole).Area-hole.Area)>1e-7 or any(w.distToShape(hole.OuterWire)[0]<1e-7 for f in result.Faces for w in f.Wires):
            raise ValueError("cutout is outside or overlaps the external profile or another cutout")
        result=result.cut(hole)
    if not result.isValid() or len(result.Faces)!=1 or len(result.Faces[0].Wires)!=len(ws):
        raise ValueError("one exterior and distinct interior loops are required")
    bb=outside.optimalBoundingBox(False,False)
    if translate:
        result.translate(A.Vector(-bb.XMin,-bb.YMin,0.))
    return result, (bb.XLength,bb.YLength),sum(w.Length for w in ws)


def compare_developments(source_wires, modeled_wires, *, align_lower_left=False) -> FlatDelta:
    """Measure source area absent in the model and vice versa, in square millimetres."""
    ref,ref_wh,ref_len=_surface(source_wires,translate=align_lower_left)
    got,got_wh,got_len=_surface(modeled_wires,translate=align_lower_left)
    return FlatDelta(ref.cut(got).Area,got.cut(ref).Area,got_len-ref_len,
                     tuple(g-r for r,g in zip(ref_wh,got_wh,strict=True)))

