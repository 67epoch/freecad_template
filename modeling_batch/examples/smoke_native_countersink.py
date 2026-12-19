"""Synthetic aperture tests for native through bores plus conical entrances."""
from math import isclose, pi
import FreeCAD as A,Part
from cad_batch.machined_plate import FlatCountersinks,apply_countersinks

for angle,n in ((90,2),(120,1)):
    d=A.newDocument()
    b=d.addObject('PartDesign::Body','Body')
    p=b.newObject('PartDesign::AdditiveBox','Stock')
    p.Length=50;p.Width=25;p.Height=10
    d.recompute()
    spec=FlatCountersinks(((12.,12.),(37.,12.))[:n],2.,5.,angle)
    result=apply_countersinks(b,spec,10.)
    cone=[f for f in result[-1].Shape.Faces if isinstance(f.Surface,Part.Cone)]
    assert len(cone)==n
    for c in cone:
        assert isclose(abs(c.Surface.SemiAngle),angle*pi/360,abs_tol=1e-8)
    d.recompute()
    A.closeDocument(d.Name)
for centers,r,angle in ((((2,2),),5,90),(((12,12),(20,12)),5,90),(((12,12),),5,10)):
    d=A.newDocument();b=d.addObject('PartDesign::Body','Body')
    p=b.newObject('PartDesign::AdditiveBox','Stock');p.Length=50;p.Width=25;p.Height=10;d.recompute()
    try: apply_countersinks(b,FlatCountersinks(centers,2.,r,angle),10)
    except ValueError: pass
    else: raise AssertionError("bad countersink accepted")
    A.closeDocument(d.Name)
print('PASS COUNTERSINK 90/120, FULL STOCK, OVERLAP AND LAND',flush=True)
