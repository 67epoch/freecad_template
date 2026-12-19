"""Synthetic native regression; run in FreeCAD with CAD_TEST_OUTPUT set."""
import os
import math
from pathlib import Path
import FreeCAD as A
from cad_batch.modeling import Figure,Plane,_sketch,polygon
from cad_batch.machined_plate import FlatCounterbores,apply_counterbores,apply_section_pocket
from cad_batch.signature import capture

def profile(*pts): return Figure(polygon(pts))
d=A.newDocument("CutIntegration")
b=d.addObject("PartDesign::Body","Body")
s=_sketch(b,"Blank",profile((0.,0.),(80.,0.),(80.,100.),(0.,100.)))
pad=b.newObject("PartDesign::Pad","Stock");pad.Profile=s;pad.Length=12.;d.recompute()
for bad in (FlatCounterbores(((1.,10.),),2.,4.,5.),FlatCounterbores(((30.,30.),(37.,30.)),2.,4.,5.),FlatCounterbores(((30.,30.),),2.,4.,12.)):
    try: apply_counterbores(b,bad,12.)
    except ValueError: pass
    else: raise AssertionError("unsafe counterbore accepted")
assert b.Tip == pad and len(b.Group)==2, [(obj.Name) for obj in b.Group]
apply_counterbores(b,FlatCounterbores(((20.,25.),(60.,75.)),2.,4.,5.),12.)
apply_section_pocket(b,figure=profile((0.,0.),(4.,0.),(0.,4.)),
    plane=Plane(u=(0.,1.,0.),v=(0.,0.,1.),normal=(1.,0.,0.)),depth_mm=80.,reversed=True)
assert abs(b.Shape.Volume-(80*100*12-2*math.pi*(2**2*7+4**2*5)-8*80))<1e-5,b.Shape.Volume
before=capture(b.Shape).digest()
f=Path(os.environ["CAD_TEST_OUTPUT"])/"machined_plate_fixture.FCStd"
d.saveAs(str(f));A.closeDocument(d.Name)
d=A.openDocument(str(f))
for key in ("Stock","ThroughHoles","Counterbores","SectionPocket"):
    d.getObject(key).touch()
d.recompute()
assert before==capture(d.Body.Shape).digest()
A.closeDocument(d.Name)
print("PASS native pocket, bore and clipped/out-of-range rejection; reopened and recomputed",flush=True)

