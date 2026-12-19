"""Synthetic through-bore pattern smoke test; requires FreeCAD runtime."""
from math import pi
import FreeCAD as A
from cad_batch.extruded_end_ops import drill_profile_pattern
from cad_batch.modeling import Figure, Circle, Plane, polygon, _sketch, _closed

d=A.newDocument("BorePatternSmoke")
try:
    b=d.addObject("PartDesign::Body","Body")
    sk=_sketch(b,"Section",Figure(polygon(((0.,0.),(2.,0.),(2.,10.),(0.,10.)))))
    pad=b.newObject("PartDesign::Pad","Stock");pad.Profile=sk;pad.Length=40;d.recompute()
    start=_closed(b).Volume
    plane=Plane(origin=(3.,0.,0.),u=(0.,1.,0.),v=(0.,0.,1.),normal=(1.,0.,0.))
    try:
        drill_profile_pattern(d,b,plane=plane,holes=(Circle((5.,8.),1.),),depth_mm=2.)
    except ValueError:
        assert b.Tip==pad and abs(_closed(b).Volume-start)<1e-8
    else:
        raise AssertionError("blind/partial bore should be rejected")
    drill_profile_pattern(d,b,plane=plane,holes=(Circle((5.,8.),1.),Circle((5.,23.),1.)),depth_mm=4.)
    assert abs(start-_closed(b).Volume-4*pi)<1e-6
    print("PASS PROFILE BORES: rejected blind stock, then completed two through bores.")
finally:
    A.closeDocument(d.Name)
