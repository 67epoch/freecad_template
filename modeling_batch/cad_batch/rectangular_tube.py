"""Editable rounded rectangular tube stock, not a bendable sheet."""
from dataclasses import dataclass
from math import cos, isfinite, radians, sin
from .modeling import Arc, Figure, Line, Plane, Source, _closed, _sketch


@dataclass(frozen=True, slots=True, kw_only=True)
class RoundedTube:
    width_mm: float
    height_mm: float
    thickness_mm: float
    outer_radius_mm: float
    length_mm: float

    def __post_init__(self) -> None:
        vals=(self.width_mm,self.height_mm,self.thickness_mm,self.outer_radius_mm,self.length_mm)
        if not all(isfinite(x) and x>0 for x in vals):
            raise ValueError("finite positive section and length required")
        if not self.thickness_mm<self.outer_radius_mm<min(self.width_mm,self.height_mm)/2:
            raise ValueError("stock must have a positive-radius inner bend and flat sides")

    def section(self) -> Figure:
        w,h,t,r=self.width_mm,self.height_mm,self.thickness_mm,self.outer_radius_mm
        return Figure(_rounded(0.,0.,w,h,r),(_rounded(t,t,w-t,h-t,r-t),))


def _rounded(x0,y0,x1,y1,r):
    cs=((x1-r,y0+r),(x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r))
    arcs=[]
    for (cx,cy),degree in zip(cs,(-90.,0.,90.,180.),strict=True):
        def at(offset):
            a=radians(degree+offset)
            return (cx+r*cos(a),cy+r*sin(a))
        arcs.append(Arc(*(at(t) for t in (0.,45.,90.))))
    return tuple(e for i,a in enumerate(arcs)
                 for e in (a,Line(a.end,arcs[(i+1)%4].start)))


def add_rectangular_tube(doc, body, source: Source, tube: RoundedTube):
    """Attach witnessed constant section stock on XZ, extending along +Y.

    Any end profiling or mounting holes are separate operations. Establish
    commercial stock radii from a drawing or mating section; never use a default.
    """
    attrs=(("DrawingCode",source.drawing_code),("Revision",source.revision),
           ("Material",source.material),("Provenance",source.provenance),("Notes",source.notes))
    if body.Document != doc or body.Tip is not None or not all(v.strip() for _,v in attrs[:-1]):
        raise ValueError("fresh body and explicit source identity required")
    for k,v in attrs:
        body.addProperty("App::PropertyString",k,"Drawing");setattr(body,k,v)
    sk=_sketch(body,"TubeSection",tube.section(),Plane(origin=(0.,tube.length_mm,0.),
                 u=(1.,0.,0.),v=(0.,0.,1.),normal=(0.,-1.,0.)))
    doc.recompute()
    f=body.newObject("PartDesign::Pad","TubeLength")
    f.Profile=sk
    f.Length=tube.length_mm
    f.Refine=True
    doc.recompute();sk.Visibility=False
    _closed(body)
    return f
