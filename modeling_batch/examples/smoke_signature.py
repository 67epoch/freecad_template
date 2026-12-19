from pathlib import Path
import os
import FreeCAD as A
from cad_batch.modeling import Source, Figure, Sheet, polygon, make_model
from cad_batch.features import hole_row
from cad_batch.signature import capture

out=Path(os.environ["CAD_TEST_OUTPUT"])
outer=polygon(((0,0),(80,0),(80,50),(0,50)))
def make(idx,xpos):
 path=out/f"signature_{idx}.FCStd"
 holes=hole_row((xpos,12.),pitch=(0.,16.),count=3,diameter=5.)
 p=Sheet(Source("DEMO","A","synthetic","synthetic"),2.,Figure(outer,holes=holes))
 make_model(p,path)
 d=A.openDocument(str(path));d.SheetMetalBase.touch();d.recompute()
 s=capture(d.Body.Shape)
 A.closeDocument(d.Name)
 return s

a,b,c=make(1,10.),make(2,10.),make(3,11.)
assert a.digest()==b.digest()
assert a.volume_mm3==c.volume_mm3 and a.bounds_mm==c.bounds_mm
assert a.digest()!=c.digest()
print("PASS GEOMETRY SIGNATURE",a.digest(),c.digest(),flush=True)
