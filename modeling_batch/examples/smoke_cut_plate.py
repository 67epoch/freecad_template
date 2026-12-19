"""Synthetic regression for cut nonmetal plate; run inside FreeCAD."""
import math
import os
from pathlib import Path
import FreeCAD as A
from cad_batch.cut_plate import CutPlate,make_cut_plate
from cad_batch.features import obround,hole_row
from cad_batch.modeling import Figure,Source,polygon

folder=Path(os.environ["CAD_TEST_OUTPUT"])
path=folder/"DEMO_CutPolymer.FCStd"
outer=polygon(((0.,0.),(75.,0.),(75.,50.),(0.,50.)))
slot=obround((25.,32.),(45.,32.),width=8.)
holes=hole_row((11.,11.),pitch=(16.,0.),count=3,diameter=6.)
v=make_cut_plate(CutPlate(Source("DEMO-CUT","A","synthetic","polymer sample"),7.,
                          Figure(outer,cutouts=(slot,), holes=holes)),path)
expected=(75*50-(20*8+math.pi*4**2)-3*math.pi*3**2)*7.
assert abs(v-expected)<1e-6
d=A.openDocument(str(path));d.PlateThickness.touch();d.recompute()
shape=d.Body.Shape
assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1
assert abs(shape.Volume-expected)<1e-6 and d.PlateThickness.TypeId=="PartDesign::Pad"
A.closeDocument(d.Name)
print("PASS CUT PLATE SMOKE",flush=True)
