"""Four explicit folds, opposing return normals, valid linked development and reopen."""
import math,os
from dataclasses import replace
from pathlib import Path
import FreeCAD as A
from cad_batch.modeling import Figure,polygon,Circle
from cad_batch.native_fold import FoldLine
from cad_batch.native_program import Bend,DevelopmentDatum,apply_fold_program
from cad_batch.signature import capture

t,r,c=.8,1.2,.4
length=62.
web,side,lip=80.,18.,9.
a=math.pi/2*(r+c*t)
width=web+2*(side+lip+2*a)
centers=(lip+a/2,lip+side+1.5*a,width-(lip+side+1.5*a),width-(lip+a/2))
order=(0,3,1,2)
bends=tuple(Bend(fold=FoldLine(name=f"Fold{i+1}",ends=((centers[j],-10.),(centers[j],length+10.)),
                  inner_radius_mm=r,angle_deg=90.,k_ansi=c,basis="synthetic specimen",
                  position="middle",move_other_side=(i in (0,3)),reverse_normal=(i in (0,1))))
            for i,j in enumerate(order))
d=A.newDocument("OpposedReturns")
b=d.addObject("PartDesign::Body","Body")
blank=Figure(polygon(((0.,0.),(width,0.),(width,length),(0.,length))),holes=(Circle((width/2,20.),4.),))
datum=DevelopmentDatum(normal=(1.,0.,0.),smallest_area_mm2=3000.,
                k_ansi=c,expected_loops=2,expected_area_mm2=width*length-math.pi*16.,
                expected_perimeter_mm=2*(width+length)+8*math.pi)
height=side+2*(r+t)
outside=web+2*(lip+2*r+t)
try:
    apply_fold_program(d,b,blank=blank,thickness_mm=t,bends=bends,formed_mm=(height,length,outside),datum=replace(datum,k_ansi=.7))
except ValueError:
    assert b.Tip is None
else:
    raise AssertionError("an unsupported K-factor mix was accepted")
apply_fold_program(d,b,blank=blank,thickness_mm=t,bends=bends,formed_mm=(height,length,outside),datum=datum)
sig=capture(b.Shape).digest()
p=Path(os.environ["CAD_TEST_OUTPUT"])/"OpposedReturns.FCStd"
assert not p.exists()
d.saveAs(str(p));A.closeDocument(d.Name)
d=A.openDocument(str(p))
for n in ("SheetMetalBase","Fold1","Fold2","Fold3","Fold4","SheetMetalUnfold"):d.getObject(n).touch()
d.recompute()
assert capture(d.Body.Shape).digest()==sig and d.SheetMetalUnfold.Shape.isValid()
A.closeDocument(d.Name)
print("PASS FOUR FOLD PROGRAM REOPEN",flush=True)
