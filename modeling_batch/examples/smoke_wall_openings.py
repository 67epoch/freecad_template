"""Synthetic group of full-wall windows plus rejection of wrong thickness."""
import FreeCAD as A
from cad_batch.modeling import Figure, Plane, _closed, _sketch, polygon
from cad_batch.extruded_end_ops import mill_wall_openings

d=A.newDocument("WindowGroupSmoke")
try:
    b=d.addObject("PartDesign::Body","Body")
    sk=_sketch(b,"Section",Figure(polygon(((0.,0.),(10.,0.),(10.,2.),(0.,2.)))))
    pad=b.newObject("PartDesign::Pad","Stock");pad.Profile=sk;pad.Length=40;d.recompute()
    before=_closed(b).Volume
    plane=Plane(origin=(0.,-1.,0.),u=(1.,0.,0.),v=(0.,0.,1.),normal=(0.,-1.,0.))
    windows=tuple(polygon(((2.,z),(8.,z),(8.,z+4.),(2.,z+4.))) for z in (6.,22.))
    try:
        mill_wall_openings(d,b,name="WrongWall",plane=plane,outlines=windows,depth_mm=4.,wall_mm=1.)
    except ValueError:
        assert b.Tip==pad
    else:
        raise AssertionError("wrong thickness should be rejected")
    mill_wall_openings(d,b,name="Windows",plane=plane,outlines=windows,depth_mm=4.,wall_mm=2.)
    assert abs(before-_closed(b).Volume-96.)<1e-6
    print("PASS WALL WINDOWS: rejected wrong wall; two closed native cuts removed 96 mm³.")
finally:
    A.closeDocument(d.Name)
