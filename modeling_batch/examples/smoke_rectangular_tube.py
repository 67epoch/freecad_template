"""Proof of stock volume, axis and native reopen without shop-specific data."""
from math import pi
from pathlib import Path
import os
import FreeCAD as App
from cad_batch.modeling import Source
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.rectangular_tube import RoundedTube,add_rectangular_tube
from cad_batch.signature import capture

p=Path(os.environ["CAD_TEST_OUTPUT"])
for key,w,h,t,r,l in (("polygon_tube",40.,63.,2.,5.,93.),("square_tube",45.,45.,2.5,6.,114.)):
    f=p/(key+".FCStd")
    d=App.newDocument("SyntheticTube")
    try:
        b=d.addObject("PartDesign::Body","Body")
        add_rectangular_tube(d,b,Source("TEST","001","synthetic stock cross-section","steel"),
                             RoundedTube(width_mm=w,height_mm=h,thickness_mm=t,outer_radius_mm=r,length_mm=l))
        a=w*h-(w-2*t)*(h-2*t)-(4-pi)*(r*r-(r-t)**2)
        s=b.Shape; bb=s.optimalBoundingBox(False,False)
        assert max(abs(d-e) for d,e in zip((bb.XLength,bb.YLength,bb.ZLength),(w,l,h),strict=True))<1e-7
        assert s.isValid() and s.isClosed() and abs(s.Volume-a*l)<1e-6
        sig=capture(s).digest()
        d.saveAs(str(f))
    finally:
        App.closeDocument(d.Name)
    verify_native_reopen(f,expected_digest=sig,features=("TubeSection","TubeLength"))
print("PASS ROUNDED TUBE STOCK REOPEN")
