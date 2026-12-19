"""Synthetic native tuple: fit, persistence, contact gap and interpenetration."""
import os
from pathlib import Path
import FreeCAD as A
import Part
from cad_batch.weldment import Contact,verify_fit

def box(d,name,x):
    b=d.addObject('PartDesign::Body',name)
    block=b.newObject('PartDesign::AdditiveBox',name+'Solid')
    block.Length=10;block.Width=12;block.Height=8
    b.Placement.Base=A.Vector(x,0,0)
    d.recompute()
    return b

doc=A.newDocument('SyntheticFit')
a,b=box(doc,'A',0),box(doc,'B',10)
spec=(Contact(first='A',second='B',expected_mm2=96),)
good=verify_fit(dict(A=a,B=b),contacts=spec)
assert good.contacts_mm2=={('A','B'):96.}
for x,word in ((9.5,'interference'),(10.5,'mating area')):
    b.Placement.Base=A.Vector(x,0,0);doc.recompute()
    try: verify_fit(dict(A=a,B=b),contacts=spec)
    except ValueError as e: assert word in str(e)
    else: raise AssertionError(word)
b.Placement.Base=A.Vector(10,0,0);doc.recompute()
p=Path(os.environ['CAD_TEST_OUTPUT'])/'SyntheticFit.FCStd'
doc.saveAs(str(p));A.closeDocument(doc.Name)
doc=A.openDocument(str(p));doc.recompute()
fresh=verify_fit(dict(A=doc.A,B=doc.B),contacts=spec)
assert fresh==good
A.closeDocument(doc.Name)
print('PASS WELDMENT FIT, GAP, COLLISION AND REOPEN',flush=True)
