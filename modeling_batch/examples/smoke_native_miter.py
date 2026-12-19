"""Synthetic regression for native parallel cuts and persistence."""
from pathlib import Path
import os

import FreeCAD as A
import Part

from cad_batch.native_miter import make_parallel_miter
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.signature import capture


def loop(left,bottom,right,top):
    vertices = [A.Vector(x,y,0) for x,y in
                ((left,bottom),(right,bottom),(right,top),(left,top))]
    return [Part.LineSegment(p,q) for p,q in zip(vertices,vertices[1:]+vertices[:1])]


for i,(w,h,length,shift) in enumerate(((18,22,75,18),(36,14,130,21))):
    d = A.newDocument()
    hole = (3,2,w-3,h-2)
    section = loop(0,0,w,h) + loop(*hole)
    body = make_parallel_miter(d,section,width_mm=w,height_mm=h,
                               length_mm=length,shift_mm=shift,label="Synthetic")
    assert abs(body.Shape.Volume-(w*h-(w-6)*(h-4))*(length-shift)) < 1e-6
    digest = capture(body.Shape).digest()
    p = Path(os.environ["CAD_TEST_OUTPUT"])/f"synthetic_miter_{i}.FCStd"
    d.saveAs(str(p))
    A.closeDocument(d.Name)
    feats = ("Section","Stock","MiterFirstTool","MiterFirst","MiterLastTool","MiterLast")
    assert verify_native_reopen(p,expected_digest=digest,features=feats) == digest

d = A.newDocument()
for width,height,length,shift,valid_section in (
    (18,22,75,75,True),(18,22,75,float("nan"),True),(18,22,75,18,False),
    (19,22,75,18,True),
):
    try:
        make_parallel_miter(d,loop(0,0,18,22) if valid_section else [],
                            width_mm=width,height_mm=height,length_mm=length,
                            shift_mm=shift,label="Rejected")
    except ValueError:
        pass
    else:
        raise AssertionError("bad miter input passed")
A.closeDocument(d.Name)
print("PASS NATIVE PARALLEL MITER: TWO SIZES AND FOUR REJECTIONS",flush=True)
