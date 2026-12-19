"""Synthetic rectangular stock verification for the full-section start miter."""
import FreeCAD as A
from cad_batch.extruded_end_ops import ObliqueStockEnd, miter_stock_start
from cad_batch.modeling import Figure, _sketch, _closed, polygon

d=A.newDocument("MiterSmoke")
try:
    b=d.addObject("PartDesign::Body","Body")
    sk=_sketch(b,"Section",Figure(polygon(((0.,0.),(10.,0.),(10.,5.),(0.,5.)))))
    pad=b.newObject("PartDesign::Pad","Stock");pad.Profile=sk;pad.Length=100;d.recompute()
    miter_stock_start(d,b,ObliqueStockEnd(x_min_end_z_mm=0.,x_max_end_z_mm=10.))
    assert abs(_closed(b).Volume-4750)<1e-6
    print("PASS STOCK MITER: 250 mm³ removed; native closed solid.")
finally:
    A.closeDocument(d.Name)
