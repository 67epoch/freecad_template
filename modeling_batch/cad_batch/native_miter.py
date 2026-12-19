"""Editable straight profile with two parallel angled cuts."""
from __future__ import annotations

from math import isfinite

from .modeling import _closed


def make_parallel_miter(doc, section, *, width_mm, height_mm, length_mm,
                        shift_mm, label):
    """Extrude XY section then cut two parallel end planes.

    Input sketch origin is the lower-left section bound. The output's
    axes are X width, Y length, Z height. Cut planes in plan are
    y=shift*(1-x/width) and y=length-shift*x/width; positive shift only.
    The section includes all closed voids, and is owned by the caller.
    """
    import FreeCAD as A
    import Part

    w, h, length, shift = width_mm, height_mm, length_mm, shift_mm
    if not all(isfinite(v) and v > 0 for v in (w,h,length,shift)) or shift >= length:
        raise ValueError("positive finite envelope and 0 < shift < length required")
    if not section:
        raise ValueError("one nonempty profile required")
    V = A.Vector
    body = doc.addObject("PartDesign::Body", "Body")
    sk = body.newObject("Sketcher::SketchObject", "Section")
    sk.Label = label
    sk.Placement = A.Placement(V(), A.Rotation(V(1,0,0),90))
    sk.addGeometry(list(section), False)
    doc.recompute()
    pad = body.newObject("PartDesign::Pad", "Stock")
    pad.Profile = sk
    pad.Length = length
    pad.Reversed = True
    doc.recompute()
    solid = _closed(pad)
    bb = solid.optimalBoundingBox(False, False)
    if max(abs(a-b) for a,b in zip(
        (bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax),(0,0,0,w,length,h)
    )) > 1e-6:
        raise ValueError("section or extrusion misaligned with the supplied envelope")
    sk.Visibility = False
    margin = max(w,h,length) * 0.1 + 1
    x0, x1 = -margin, w + margin
    slope = shift/w
    previous = pad
    for name, yl, sense in (("MiterFirst",shift,-1),("MiterLast",length,1)):
        base = ((x0,yl-slope*x0),(x1,yl-slope*x1))
        far = (min(y for _,y in base) if sense < 0 else max(y for _,y in base)) + sense*margin
        points = (*base,(x1,far),(x0,far))
        trim = body.newObject("Sketcher::SketchObject",name+"Tool")
        trim.Placement = A.Placement(V(0,0,h+margin),A.Rotation())
        trim.addGeometry([Part.LineSegment(V(*p,0),V(*q,0))
                          for p,q in zip(points,points[1:]+points[:1])],False)
        doc.recompute()
        cut = body.newObject("PartDesign::Pocket",name)
        cut.Profile = trim
        cut.Length = h+2*margin
        doc.recompute()
        _closed(cut)
        trim.Visibility = previous.Visibility = False
        cut.Visibility = True
        previous = cut
    result = _closed(body)
    if abs(result.Volume - solid.Volume*(length-shift)/length) > max(1e-5,solid.Volume*1e-8):
        raise ValueError("parallel cuts do not preserve the expected effective length")
    return body
