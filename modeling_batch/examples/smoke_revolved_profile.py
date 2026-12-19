"""Synthetic native sleeve check, including exact geometry and reopen."""
import math,os
from pathlib import Path
import FreeCAD as A,Part
from cad_batch.modeling import Source
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.revolved_profile import make_revolved_profile
from cad_batch.signature import capture

p=Path(os.environ["CAD_TEST_OUTPUT"])/"SyntheticRevolvedSleeve.FCStd"
src=Source("TEST-REVOLVE","A","generic fixture dimensions","synthetic")
volume=make_revolved_profile(src,((4,0),(5,0),(6,1),(6,31),(5,32),(4,32)),p)
expected=math.pi*(30*20+2*((36+30+25)/3-16))
assert abs(volume-expected)<1e-8
d=A.openDocument(str(p)); shape=d.Body.Shape
digest=capture(shape).digest()
cylinders=sorted(f.Surface.Radius for f in shape.Faces if isinstance(f.Surface,Part.Cylinder))
assert cylinders==[4.,6.]
A.closeDocument(d.Name)
assert verify_native_reopen(p,expected_digest=digest,features=('Revolution',))==digest
print('PASS NATIVE REVOLUTION AND GENERIC REOPEN',flush=True)
