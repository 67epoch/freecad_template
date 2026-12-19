"""Native local end relief and one-wall bore with negative test cases."""
from math import pi
from pathlib import Path
from os import environ
import FreeCAD as A
from cad_batch.extruded_end_ops import EndRelief, WallBore, mill_end, drill_one_wall
from cad_batch.modeling import Figure,polygon,_sketch
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.signature import capture

out=Path(environ["CAD_TEST_OUTPUT"])/"MachinedTube.FCStd"
d=A.newDocument("MachinedTube")
try:
    b=d.addObject("PartDesign::Body","Body")
    sk=_sketch(b,"StockSection",Figure(polygon(((0,0),(40,0),(40,20),(0,20))),
                (polygon(((2,2),(38,2),(38,18),(2,18))),)))
    d.recompute()
    pad=b.newObject("PartDesign::Pad","Stock");pad.Profile=sk;pad.Length=100
    d.recompute();sk.Visibility=False
    contour=polygon(((4,0),(36,0),(36,2),(4,2)))
    try:mill_end(d,b,EndRelief(contour=contour,length_mm=99,depth_mm=12))
    except ValueError:pass
    else:raise AssertionError("wrong source end was accepted")
    mill_end(d,b,EndRelief(contour=contour,length_mm=100,depth_mm=12))
    for bad in (WallBore(x_mm=20,station_mm=30,plane_y_mm=3,radius_mm=4,wall_mm=2),
                WallBore(x_mm=20,station_mm=30,plane_y_mm=0,radius_mm=4,wall_mm=3)):
        try:drill_one_wall(d,b,bad)
        except ValueError:pass
        else:raise AssertionError("unregistered or partial bore accepted")
    drill_one_wall(d,b,WallBore(x_mm=20,station_mm=30,plane_y_mm=0,radius_mm=4,wall_mm=2))
    assert abs(b.Shape.Volume-((800-36*16)*100-32*2*12-pi*16*2))<1e-6
    sig=capture(b.Shape).digest()
    d.saveAs(str(out))
finally:
    A.closeDocument(d.Name)
verify_native_reopen(out,expected_digest=sig,
                     features=("StockSection","Stock","ClearEndProfile","EndNotch","DrillProfile","OneWallDrill"))
print("END_OPS_NEGATIVES_AND_REOPEN_PASS",flush=True)
