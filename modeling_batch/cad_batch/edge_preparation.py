"""Two symmetric edge chamfers on one full planar side of flat native stock."""
from dataclasses import dataclass
from math import isfinite

from .modeling import _closed


@dataclass(frozen=True, slots=True, kw_only=True)
class PairedEdgePreparation:
    name: str
    side_x_mm: float
    y_limits_mm: tuple[float, float]
    z_limits_mm: tuple[float, float]
    leg_mm: float

    def __post_init__(self):
        lo, hi = self.y_limits_mm
        bottom, top = self.z_limits_mm
        if (not self.name.isidentifier()
                or not all(isfinite(x) for x in (self.side_x_mm,lo,hi,bottom,top,self.leg_mm))
                or hi<=lo or not 0<2*self.leg_mm<top-bottom):
            raise ValueError("explicit full span and two chamfers leaving a positive land are required")


def apply_paired_edge_preparation(doc, body, spec: PairedEdgePreparation):
    """Avoid hard-coded edge indexes; reject split, ambiguous, or curved sides."""
    import Part
    shape=_closed(body)
    base=body.Tip
    if base is None or doc.getObject(spec.name):
        raise ValueError("a native base and a new feature name are required")
    choices=[]
    for z in spec.z_limits_mm:
        matches=[]
        for i, edge in enumerate(shape.Edges,1):
            if len(edge.Vertexes)!=2 or not isinstance(edge.Curve,Part.Line):
                continue
            pts=sorted((v.Point for v in edge.Vertexes),key=lambda p:p.y)
            if all(abs(p.x-spec.side_x_mm)<1e-6 and abs(p.z-z)<1e-6 and abs(p.y-y)<1e-6
                   for p,y in zip(pts,spec.y_limits_mm,strict=True)):
                matches.append(f"Edge{i}")
        if len(matches)!=1:
            raise ValueError(f"expected one full-span straight edge at z={z}, found {len(matches)}")
        choices+=matches
    obj=body.newObject("PartDesign::Chamfer",spec.name)
    try:
        obj.Base=(base,choices)
        obj.Size=spec.leg_mm
        doc.recompute()
        if body.Tip!=obj or abs(shape.Volume-_closed(body).Volume
                 -spec.leg_mm**2*(spec.y_limits_mm[1]-spec.y_limits_mm[0]))>1e-4:
            raise ValueError("unexpected bevel volume or native feature recompute failure")
    except Exception:
        doc.removeObject(obj.Name);body.Tip=base;base.Visibility=True;doc.recompute()
        raise
    base.Visibility=False
    return obj
