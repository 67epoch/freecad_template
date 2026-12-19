"""Synthetic vertical support Fold Wall test; no project parameters."""
import os
from pathlib import Path

import FreeCAD as A
from SheetMetalBaseCmd import SMBaseBend
from cad_batch.modeling import Figure,polygon,_sketch
from cad_batch.native_wall import Wall,add_wall
from cad_batch.native_fold import FoldLine,SupportPlane,fold_on_plane
from cad_batch.signature import capture

p=Path(os.environ["CAD_TEST_OUTPUT"])
d=A.newDocument("SyntheticPlane")
b=d.addObject("PartDesign::Body","Body")
sk=_sketch(b,"BaseProfile",Figure(polygon(((0.,0.),(60.,0.),(60.,30.),(0.,30.)))))
d.recompute()
base=b.newObject("PartDesign::FeaturePython","SheetMetalBase")
SMBaseBend(base,sk);base.Thickness=2.;d.recompute()
z0,z1=sorted({round(v.Point.z,6) for v in base.Shape.Vertexes})
add_wall(d,b,Wall(name="Primary",side_vertices=((60.,0.,z0),(60.,30.,z0),(60.,0.,z1),(60.,30.,z1)),
               angle_deg=90,inner_radius_mm=2,length_mm=20,length_rule="Tangential",position="Material Outside",invert=False))
fold_on_plane(d,b,FoldLine(name="Return",ends=((12.,-10.),(12.,40.)),inner_radius_mm=2.,angle_deg=90.,
    k_ansi=.5,basis="synthetic setup",position="middle",move_other_side=False,reverse_normal=False),
    SupportPlane(origin=(62.,0.,0.),x=(0.,0.,1.),y=(0.,1.,0.),outward_normal=(-1.,0.,0.)))
out=p/"DEMO_Plane.FCStd"; assert not out.exists()
d.saveAs(str(out));A.closeDocument(d.Name)
sign=[]
for _ in range(2):
 d=A.openDocument(str(out))
 d.SheetMetalBase.touch();d.recompute();d.Primary.touch();d.recompute();d.Return.touch();d.recompute()
 sig=capture(d.Body.Shape);assert sig.solids==1 and d.Return.Proxy.__class__.__name__=="SMFoldWall"
 sign.append(sig.digest());A.closeDocument(d.Name)
assert sign[0]==sign[1]
print("PASS VERTICAL SUPPORT",flush=True)
