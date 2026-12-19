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


from dataclasses import replace
from cad_batch.modeling import Source
from cad_batch.workflow import Facts, Request, build

q = Request(source=Source("DEMO-RETURN", "A", "fixture", "fixture metal"), figure=sketch,
            reference_blank=sketch, parallel_spec=settings, development_proof=proof,
            facts=Facts(category="sheet", thickness_mm=t, bend_count=2, cut_stage="flat",
                        three_dimensional_form=False, fold_family="parallel_returns"))
folder = Path(os.environ["CAD_TEST_OUTPUT"])
bad = folder / "ShouldNotPublish.FCStd"
shifted = replace(sketch, cutouts=(obround((width/2+1,23.),(width/2+1,34.),width=6.),))
try:
    build(replace(q, reference_blank=shifted), bad)
except ValueError as e:
    assert not bad.exists() and "positional mismatch" in str(e), e
else:
    raise AssertionError("shifted source opening was accepted")
out = folder / "ThroughWorkflow.FCStd"
assert abs(build(q, out)-expected_volume)<1.e-5 and out.stat().st_size>0
try:
    build(q, out)
except ValueError as e:
    assert "new FCStd" in str(e)
else:
    raise AssertionError("overwrote existing model")
print("PASS WORKFLOW PARALLEL RETURNS, SLOT POSITION, REOPEN, NO OVERWRITE", flush=True)
