"""Native paired straight-flange end trim on a constant-section U-channel.

Axes follow straight_flange_pair: X across web, +Y down seam, +Z up flange.
A trim is constrained to the straight flanges, not radii or the web.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Literal

from .machined_plate import apply_section_pocket
from .modeling import Figure, Plane, _closed, polygon


@dataclass(frozen=True, slots=True, kw_only=True)
class PairedEndTaper:
    length_mm: float
    end_height_mm: float
    straight_flange_start_mm: float
    thickness_mm: float
    end: Literal["start", "finish"] = "start"

    def validate(self, *, flange_height_mm: float, seam_mm: float) -> None:
        dims=(self.length_mm,self.end_height_mm,self.straight_flange_start_mm,
              self.thickness_mm,flange_height_mm,seam_mm)
        if not all(isfinite(v) and v > 0 for v in dims):
            raise ValueError("finite positive source-backed dimensions required")
        if self.end not in ("start","finish") or self.length_mm>=seam_mm:
            raise ValueError("trim requires a verified terminal and must end before the opposite end")
        if not self.thickness_mm<self.straight_flange_start_mm<self.end_height_mm<flange_height_mm:
            raise ValueError("trim must stay strictly above both flange tangencies")


def apply_paired_end_taper(body, spec: PairedEndTaper):
    """Apply one editable through pocket; prove the exact expected initial cut volume."""
    import FreeCAD as A, Part
    native={o.Name for o in body.Group}
    if not {"LeftFlange","RightFlange","WebProfile"}.issubset(native) or body.Tip.Name!="RightFlange":
        raise ValueError("expected an untrimmed straight native flange pair")
    s=_closed(body)
    b=s.optimalBoundingBox(False,False)
    spec.validate(flange_height_mm=b.ZMax,seam_mm=b.YLength)
    if abs(b.ZMin)>1e-6:
        raise ValueError("flanges must be above the channel web")
    leg_props=[body.Document.getObject(n) for n in ("LeftFlange","RightFlange")]
    for f in leg_props:
        rad=getattr(f,"radius",None)
        if rad is None or abs((rad.Value if hasattr(rad,"Value") else float(rad))+spec.thickness_mm-spec.straight_flange_start_mm)>1e-6:
            raise ValueError("both native bend radii must match the confirmed tangent height")
    inside=(spec.end_height_mm,b.ZMax)
    slope=(inside[1]-inside[0])/spec.length_mm
    ep=min(1.,.5*(inside[0]-spec.straight_flange_start_mm)/slope)
    start,sign=(b.YMin,1.) if spec.end=="start" else (b.YMax,-1.)
    coords=tuple((start+sign*y,z) for y,z in (
        (-ep,inside[0]-slope*ep),(spec.length_mm+ep,b.ZMax+slope*ep),
        (spec.length_mm+ep,b.ZMax+slope*ep+1.),(-ep,b.ZMax+slope*ep+1.)))
    pos=b.XMin-1.
    profile=Part.Face(Part.makePolygon([A.Vector(pos,*pt) for pt in (*coords,coords[0])]))
    tool=profile.extrude(A.Vector(b.XLength+2,0,0))
    expected=spec.thickness_mm*spec.length_mm*(b.ZMax-spec.end_height_mm)
    if abs(s.common(tool).Volume-expected)>1e-4:
        raise ValueError("trim must remove precisely two matching triangular strips")
    result=apply_section_pocket(body,figure=Figure(polygon(coords)),
                                plane=Plane(origin=(pos,0.,0.),u=(0.,1.,0.),v=(0.,0.,1.),normal=(1.,0.,0.)),
                                depth_mm=b.XLength+2.,reversed=True)
    if abs(s.Volume-_closed(body).Volume-expected)>1e-4:
        raise ValueError("native pocket differs from independent triangular removal")
    return result
