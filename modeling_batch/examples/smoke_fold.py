"""Synthetic one-bend smoke test with exact independent developed dimensions."""
from pathlib import Path
from math import pi, sqrt
import FreeCAD as A
from cad_batch.modeling import Arc, Figure, FlatCheck, FoldedSheet, Line, Plane, Source, Step, make_model, polygon
ey=sqrt(.5)
circle=(Arc((2,4),(4-2*ey,4-2*ey),(4,2)),Line((4,2),(4,0)),
        Arc((4,0),(4-4*ey,4-4*ey),(0,4)),Line((0,4),(2,4)))
steps=(Step("Upright",Plane(),20,Figure(polygon(((0,4),(2,4),(2,16),(0,16))))),
       Step("Bend",Plane(),20,Figure(circle)),
       Step("Return",Plane(),20,Figure(polygon(((4,0),(17,0),(17,2),(4,2))))))
run=Path.cwd()/"smoke-output"/"synthetic_bend.FCStd"
flat=12+13+3*pi/2
errs=[]
# Discover the test coupon's root face only; real recipes must specify their source-backed face.
for f in range(1,20):
    chk=FlatCheck(f"Face{f}",.5,"synthetic independently calculated allowance",(flat,20),flat*20,2*(flat+20),1)
    try:
        make_model(FoldedSheet(Source("DEMO-BEND","01","synthetic test only","sheet sample"),steps,chk),run)
    except Exception as e:
        errs.append(str(e))
    else:
        break
else:
    raise AssertionError(errs)
d=A.openDocument(str(run))
d.SheetMetalUnfold.touch();d.recompute()
assert d.Body.Shape.isClosed() and d.Body.Shape.isValid()
assert d.SheetMetalUnfold.Proxy.__class__.__name__=="SMUnfold"
assert d.SheetMetalUnfold.Shape.isValid()
A.closeDocument(d.Name)
print("PASS NATIVE FOLD AND UNFOLD",flush=True)
