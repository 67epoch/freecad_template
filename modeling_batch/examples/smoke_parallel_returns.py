"""Independent dimensions for two synthetic formed parts plus native reopening."""
import math
import os
from pathlib import Path
import FreeCAD as A
from cad_batch.features import rounded_rectangle,obround
from cad_batch.modeling import Figure
from cad_batch.parallel_returns import ParallelReturns,DevelopmentProof,add_parallel_returns
from cad_batch.signature import capture

for j,t,r,web,leg,span in ((1,2.,3.,60.,12.,100.),(2,3.,4.,65.,15.,110.)):
    allowance=(r+.4*t)*math.pi/2
    width=web+2*(leg+allowance)
    sketch=Figure(rounded_rectangle(width,span,4.),
                  (obround((width/2,23.),(width/2,34.),width=6.),))
    settings=ParallelReturns(blank_mm=(width,span),bend_centers_x_mm=(leg+allowance/2,width-leg-allowance/2),
                             formed_mm=(web+2*(r+t),span,leg+r+t),
                             thickness_mm=t,inner_radius_mm=r,allowance_source="synthetic independent tangency dimensions")
    area=width*span-(4-math.pi)*16-6*11-math.pi*9
    perimeter=2*(width+span)-32+8*math.pi+22+6*math.pi
    proof=DevelopmentProof(area_mm2=area,perimeter_mm=perimeter,closed_loops=2)
    assert abs(settings.k_ansi()-.4)<1e-10
    d=A.newDocument("ParallelReturns");body=d.addObject("PartDesign::Body","Body")
    try: add_parallel_returns(d,body,sketch,settings,DevelopmentProof(area_mm2=area,perimeter_mm=perimeter,closed_loops=3))
    except ValueError: assert body.Tip is None
    else: raise AssertionError("invalid loop-count proof accepted")
    add_parallel_returns(d,body,sketch,settings,proof)
    expected_volume=(area+2*span*(.5-.4)*t*math.pi/2)*t
    assert abs(body.Shape.Volume-expected_volume)<1e-5,(body.Shape.Volume,expected_volume)
    sig=capture(body.Shape).digest()
    out=Path(os.environ["CAD_TEST_OUTPUT"])/f"ParallelReturns{j}.FCStd"
    assert not out.exists()
    d.saveAs(str(out));A.closeDocument(d.Name)
    d=A.openDocument(str(out))
    for n in ("SheetMetalBase","Fold1","Fold2","SheetMetalUnfold"):d.getObject(n).touch()
    d.recompute()
    assert capture(d.Body.Shape).digest()==sig and d.SheetMetalUnfold.Shape.isValid()
    A.closeDocument(d.Name)
    print("PASS SYNTHETIC PARALLEL RETURNS",j,flush=True)
