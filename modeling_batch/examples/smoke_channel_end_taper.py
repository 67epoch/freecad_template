"""Synthetic two-radius/terminal regression for the native channel-end taper."""
from dataclasses import replace
from pathlib import Path
import os
import FreeCAD as App
from cad_batch.modeling import Source
from cad_batch.straight_flange_pair import Flange,StraightFlangePair,make_flange_pair
from cad_batch.channel_end_taper import PairedEndTaper,apply_paired_end_taper
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.signature import capture

p=Path(os.environ["CAD_TEST_OUTPUT"])
for side,t,rad,straight in (("start",3.,5.,28.),("finish",4.,4.,27.)):
    path=p/(side+".FCStd")
    l=Flange(radius_mm=rad,straight_mm=straight)
    make_flange_pair(StraightFlangePair(source=Source("synthetic","1","regression","steel"),
                      straight_web_mm=50.,seam_mm=60.,thickness_mm=t,left=l,right=l),path)
    d=App.openDocument(str(path))
    try:
        d.recompute()
        b=d.Body
        s=PairedEndTaper(length_mm=18.,end_height_mm=19.,straight_flange_start_mm=t+rad,thickness_mm=t,end=side)
        try:apply_paired_end_taper(b,replace(s,straight_flange_start_mm=t+rad-1))
        except ValueError:assert b.Tip.Name=="RightFlange"
        else:raise AssertionError("wrong radius/tangency accepted")
        old=b.Shape.Volume
        apply_paired_end_taper(b,s)
        assert abs(old-b.Shape.Volume-t*18*(t+rad+straight-19.))<1e-5
        sig=capture(b.Shape).digest()
        d.save()
    finally:
        App.closeDocument(d.Name)
    verify_native_reopen(path,expected_digest=sig,features=("SectionPocket",))
print("PASS NATIVE TAPER BOTH ENDS")
