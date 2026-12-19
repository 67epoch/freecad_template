"""Synthetic smoke test in one FreeCAD session: no production models."""
from pathlib import Path
from math import pi
import FreeCAD as A
from cad_batch.batch import Job, run_batch
from cad_batch.modeling import Source, Sheet, Figure, Circle, polygon
root=Path.cwd()/"smoke-output"
jobs=[]
for index in range(4):
    w=65+index*7
    p=polygon(((0,0),(w,0),(w,30),(0,30)))
    spec=Sheet(Source(f"DEMO-{index}","01","synthetic QA only","sheet sample"),
               2,Figure(p,holes=(Circle((10,15),3),)))
    jobs.append(Job(spec,root/f"DEMO_{index}.FCStd"))
results=run_batch(jobs)
for index,(r,j) in enumerate(zip(results,jobs,strict=True)):
    w=65+index*7
    assert r.failure is None,(index,r.failure)
    assert abs(r.volume_mm3-(w*30-pi*9)*2)<.02
    d=A.openDocument(str(j.output))
    d.recompute()
    base=d.SheetMetalBase
    assert base.Proxy.__class__.__name__=="SMBaseBend"
    assert base.Shape.isValid() and base.Shape.isClosed() and len(base.Shape.Solids)==1
    A.closeDocument(d.Name)
    print(index,round(r.volume_mm3,4),f"{r.seconds:.3f}s",flush=True)
print("PASS NATIVE 4",flush=True)
