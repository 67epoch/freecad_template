import math
from pathlib import Path
import FreeCAD as A, Part
from cad_batch.modeling import _sketch, Figure, polygon
from cad_batch.native_wall import Wall, add_wall
from SheetMetalBaseCmd import SMBaseBend
from SheetMetalNewUnfolder import BendAllowanceCalculator, unfold
from SheetMetalUnfoldCmd import SMUnfold
import os
p=Path(os.environ['CAD_TEST_OUTPUT'])
assert p.is_dir()

def resolve_base(shape):
 candidates=[(i,f) for i,f in enumerate(shape.Faces) if isinstance(f.Surface,Part.Plane) and f.normalAt(0,0).z>.99 and f.Area>1000]
 assert len(candidates)==1,candidates
 return candidates[0][0]
for name, edges in [
 ("L", [(60,False)]),
 ("U", [(60,False),(0,False)]),
 ("Z", [(60,False),(0,True)]),
]:
 d=A.newDocument(name)
 b=d.addObject("PartDesign::Body","Body")
 sketch=_sketch(b,"BaseProfile",Figure(polygon(((0.,0.),(60.,0.),(60.,30.),(0.,30.)))))
 d.recompute()
 base=b.newObject("PartDesign::FeaturePython","SheetMetalBase")
 SMBaseBend(base,sketch);base.Thickness=2.;d.recompute(); sketch.Visibility=False
 z0,z1=sorted({round(v.Point.z,6) for v in base.Shape.Vertexes})
 for i,(x,inv) in enumerate(edges):
  wall=Wall(name=f"NativeBend{i+1}",side_vertices=((x,0,z0),(x,30,z0),(x,0,z1),(x,30,z1)),angle_deg=90,inner_radius_mm=2,length_mm=20,length_rule="Tangential",position="Material Outside",invert=inv)
  add_wall(d,b,wall)
 ref=resolve_base(b.Shape)
 f=d.addObject("Part::FeaturePython","SheetMetalUnfold")
 SMUnfold(f,b,[f"Face{ref+1}"])
 f.KFactorStandard="ansi"; f.KFactor=.5
 d.recompute(); assert f.Shape.isValid() and not f.Shape.isNull()
 fp=p/f"{name}.FCStd"; assert not fp.exists()
 d.saveAs(str(fp));A.closeDocument(d.Name)
 d=A.openDocument(str(fp))
 for i in range(len(edges)): d.getObject(f"NativeBend{i+1}").touch()
 d.SheetMetalUnfold.touch();d.recompute()
 assert d.SheetMetalUnfold.Shape.isValid() and not d.SheetMetalUnfold.Shape.isNull()
 b=d.Body; shape=b.Shape
 assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1
 assert all(d.getObject(f"NativeBend{i+1}").Proxy.__class__.__name__=="SMBendWall" for i in range(len(edges)))
 wall_signs=[]
 for f in shape.Faces:
  s=f.Surface
  if isinstance(s,Part.Plane) and abs(f.normalAt(0,0).x)>.99 and f.Area>200:
   wall_signs.append((round(f.CenterOfMass.x,3),round(f.CenterOfMass.z,3)))
 cylinders=[f.Surface.Radius for f in shape.Faces if isinstance(f.Surface,Part.Cylinder)]
 assert sorted(round(r,6) for r in cylinders)==sorted([2.,4.]*len(edges)),cylinders
 e,bb=unfold(shape,resolve_base(shape),BendAllowanceCalculator.from_single_value(.5,"ansi"))
 w=[Part.Wire(q) for q in Part.sortEdges(e)]
 assert len(bb)==len(edges) and len(w)==1 and w[0].isClosed()
 lo=[z for _,z in wall_signs]
 if name=="U": assert len(lo)==4 and min(lo)>z1,wall_signs
 if name=="Z": assert len(lo)==4 and min(lo)<z0 and max(lo)>z1,wall_signs
 width=30.; tangent_leg=16.; neutral_radius=3.
 assert abs(Part.Face(w[0]).Area-width*(60+len(edges)*(tangent_leg+math.pi/2*neutral_radius)))<1e-5
 print("PASS ADD WALL",name,len(bb),round(Part.Face(w[0]).Area,6),wall_signs,flush=True)
 A.closeDocument(d.Name)

# A second non-orthogonal straight flange is selected by the B-rep terminal.
from cad_batch.native_wall import find_straight_terminal
d=A.newDocument("ChainedWall")
try:
    b=d.addObject("PartDesign::Body","Body")
    sketch=_sketch(b,"Web",Figure(polygon(((0,0),(120,0),(120,35),(0,35)))))
    d.recompute()
    base=b.newObject("PartDesign::FeaturePython","SheetMetalBase")
    SMBaseBend(base,sketch);base.Thickness=2;d.recompute()
    z0,z1=sorted({v.Point.z for v in base.Shape.Vertexes})
    add_wall(d,b,Wall(name="First",side_vertices=((120,0,z0),(120,35,z0),(120,0,z1),(120,35,z1)),
                      angle_deg=45,inner_radius_mm=2,length_mm=22,length_rule="Leg",
                      position="Material Outside",invert=True))
    terminus=find_straight_terminal(b.Shape,axis="x",sign=1,beyond_mm=130,span_axis="y",span_mm=35,thickness_mm=2)
    for bad in (-10,1000):
        try:
            find_straight_terminal(b.Shape,axis="x",sign=1,beyond_mm=bad,span_axis="y",span_mm=35,thickness_mm=2)
        except ValueError:
            pass
        else:
            raise AssertionError("ambiguous/absent terminal was accepted")
    add_wall(d,b,Wall(name="Second",side_vertices=terminus,angle_deg=45,inner_radius_mm=2,
                      length_mm=18,length_rule="Leg",position="Material Outside",invert=True))
    s=b.Shape
    assert s.isValid() and s.isClosed() and len(s.Solids)==1
    assert abs(s.Volume-35*2*(120+22+18+math.pi/2*3))<1e-6
    print("PASS CHAINED 45 TERMINAL AND REJECTIONS",flush=True)
finally:
    A.closeDocument(d.Name)
