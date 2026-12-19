"""Native full revolution for explicitly dimensioned off-axis radial sections."""
from math import isfinite
from pathlib import Path

from .modeling import Figure,Plane,Source,_closed,_sketch,polygon


def make_revolved_profile(source: Source, section_mm: tuple[tuple[float,float], ...], output: Path) -> float:
    """Revolve (radius, axial position) in one editable FreeCAD Revolution.

    Restricted to fully off-axis sections to avoid singular or ambiguous solids.
    The caller must compare fit dimensions, tolerances and source sections.
    """
    import FreeCAD as A

    output=Path(output)
    if output.suffix!=".FCStd" or output.exists():
        raise ValueError("a new FCStd output is required")
    if len(section_mm)<3 or any(r<=0 or not isfinite(r) or not isfinite(z) for r,z in section_mm):
        raise ValueError("a finite, closed off-axis section is required")
    attrs={'DrawingCode':source.drawing_code,'Revision':source.revision,'Material':source.material,
           'Provenance':source.provenance,'Notes':source.notes}
    if not all(attrs[k].strip() for k in ('DrawingCode','Revision','Material','Provenance')):
        raise ValueError("controlled drawing identity and material required")
    doc=A.newDocument("RevolvedStock")
    try:
        body=doc.addObject("PartDesign::Body","Body");body.Label=source.drawing_code
        for k,v in attrs.items():body.addProperty("App::PropertyString",k,"Drawing");setattr(body,k,v)
        sketch=_sketch(body,"AxialProfile",Figure(polygon(section_mm)),
                       Plane(origin=(0,0,0),u=(1,0,0),v=(0,0,1),normal=(0,-1,0)))
        doc.recompute()
        feature=body.newObject("PartDesign::Revolution","Revolution")
        feature.Profile=sketch
        feature.ReferenceAxis=(sketch,["V_Axis"])
        feature.Angle=360.
        feature.Refine=True
        doc.recompute();sketch.Visibility=False
        volume=_closed(body).Volume
        doc.saveAs(str(output))
        return volume
    finally:
        A.closeDocument(doc.Name)
