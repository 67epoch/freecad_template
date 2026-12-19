"""Closed spline-and-line cut profile, native Pad, and save/reopen test."""
from pathlib import Path
import os
import FreeCAD as A, Part
from cad_batch.planar_spline import ClampedSpline,native_geometry
from cad_batch.signature import capture

a=(0.,0.); b=(20.,0.)
spec=ClampedSpline(poles_xy=(a,(0.,14.),(20.,14.),b),knots_expanded=(0.,)*4+(1.,)*4,degree=3)
try: ClampedSpline(poles_xy=spec.poles_xy,knots_expanded=(0.,)*3+(1.,)*5,degree=3).knot_table()
except ValueError: pass
else: raise AssertionError("malformed clamp accepted")
curve=native_geometry(spec)
assert abs(curve.value(.5).y-10.5)<1e-9
r=ClampedSpline(poles_xy=spec.poles_xy,knots_expanded=spec.knots_expanded,degree=3,weights=(1.,2.,2.,1.))
assert native_geometry(r).value(.5).y>10.5
d=A.newDocument("SplineCut")
body=d.addObject("PartDesign::Body","Body")
s=body.newObject("Sketcher::SketchObject","Profile")
for g in (curve,Part.LineSegment(A.Vector(*b,0.),A.Vector(*a,0.))):s.addGeometry(g,False)
f=body.newObject("PartDesign::Pad","Thickness");f.Profile=s;f.Length=2.
d.recompute()
shape=body.Shape
assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1 and abs(shape.Volume-336.)<1e-5
sig=capture(shape).digest()
path=Path(os.environ["CAD_TEST_OUTPUT"])/"SplineCut.FCStd"
assert not path.exists()
d.saveAs(str(path));A.closeDocument(d.Name);d=A.openDocument(str(path))
d.Profile.touch();d.Thickness.touch();d.recompute()
assert capture(d.Body.Shape).digest()==sig
A.closeDocument(d.Name)
print("PASS NATIVE SPLINE SPLIT PROFILE REOPEN",flush=True)
