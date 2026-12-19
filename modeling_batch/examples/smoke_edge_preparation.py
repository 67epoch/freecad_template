from pathlib import Path
from os import environ
import FreeCAD as A
from cad_batch.edge_preparation import PairedEdgePreparation,apply_paired_edge_preparation
from cad_batch.modeling import Figure,Sheet,Source,make_model,polygon
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.signature import capture

for width,length,thick,leg in ((52,73,14,3),(36,54,8,2)):
    f=Path(environ["CAD_TEST_OUTPUT"])/f"BEVEL_{width}.FCStd"
    make_model(Sheet(Source("SYN","A","synthetic drawing","steel"),thick,
                     Figure(polygon(((0,0),(width,0),(width,length),(0,length))))),f)
    d=A.openDocument(str(f));d.recompute();bb=d.Body.Shape.BoundBox
    for x,c in ((-1,leg),(0,thick/2)):
        try:
            p=PairedEdgePreparation(name="Rejected",side_x_mm=x,y_limits_mm=(0,length),
                                    z_limits_mm=(bb.ZMin,bb.ZMax),leg_mm=c)
            apply_paired_edge_preparation(d,d.Body,p)
        except ValueError:pass
        else:raise AssertionError("invalid bevel did not fail")
    p=PairedEdgePreparation(name="Prep",side_x_mm=0,y_limits_mm=(0,length),
                            z_limits_mm=(bb.ZMin,bb.ZMax),leg_mm=leg)
    s=apply_paired_edge_preparation(d,d.Body,p).Shape
    assert abs(s.Volume-(width*thick-leg**2)*length)<1e-6
    sig=capture(s).digest()
    d.save();A.closeDocument(d.Name)
    verify_native_reopen(f,expected_digest=sig,features=("FlatCutProfile","SheetMetalBase","Prep"))
    print("PAIRED_PREP_PASS",width,flush=True)
