"""Synthetic native Fold Wall regression with independent blank-area control."""
import math
import os
from pathlib import Path

import FreeCAD as A
import Part
from SheetMetalBaseCmd import SMBaseBend
from SheetMetalNewUnfolder import BendAllowanceCalculator, unfold
from SheetMetalUnfoldCmd import SMUnfold
from cad_batch.features import rounded_rectangle
from cad_batch.modeling import Figure, _sketch
from cad_batch.native_fold import FoldLine, fold_on_blank_top
from cad_batch.signature import capture

folder = Path(os.environ["CAD_TEST_OUTPUT"])
width, length, thickness, corner, inner_r, k, degrees = 48., 83., 3., 5., 4., .5, 60.
d = A.newDocument("SyntheticFoldLine")
body = d.addObject("PartDesign::Body", "Body")
profile = _sketch(body, "BlankProfile", Figure(rounded_rectangle(width, length, corner)))
d.recompute()
base = body.newObject("PartDesign::FeaturePython", "SheetMetalBase")
SMBaseBend(base, profile)
base.Thickness = thickness
d.recompute()
profile.Visibility=False
fold = fold_on_blank_top(d, body, FoldLine(name="FoldOnLine", ends=((-10., 33.), (width+10., 33.)),
    inner_radius_mm=inner_r, angle_deg=degrees, k_ansi=k, basis="synthetic measured trial",
    position="middle", move_other_side=False, reverse_normal=False))
shape = body.Shape
expected_area = width * length - (4-math.pi) * corner**2
sig = capture(shape).digest()
assert abs(shape.Volume - expected_area*thickness) < .001
cyl = sorted(round(f.Surface.Radius,6) for f in shape.Faces if isinstance(f.Surface,Part.Cylinder)
             and f.Area>50)
assert cyl==[inner_r,inner_r+thickness],cyl
reference = [i for i,f in enumerate(shape.Faces) if isinstance(f.Surface,Part.Plane) and
             f.normalAt(0,0).z>.99 and f.Area>1000]
assert len(reference)==1
outline, bends = unfold(shape,reference[0],BendAllowanceCalculator.from_single_value(k,"ansi"))
w = [Part.Wire(x) for x in Part.sortEdges(outline)]
assert len(bends)==1 and len(w)==1 and w[0].isClosed()
assert abs(Part.Face(w[0]).Area-expected_area)<.001
flat=d.addObject("Part::FeaturePython","SheetMetalUnfold")
SMUnfold(flat,fold,[f"Face{reference[0]+1}"])
flat.KFactorStandard="ansi";flat.KFactor=k
d.recompute()
out = folder/"DEMO_FoldLine.FCStd"; assert not out.exists()
d.saveAs(str(out))
A.closeDocument(d.Name)
d=A.openDocument(str(out))
d.FoldOnLine.touch(); d.SheetMetalUnfold.touch(); d.recompute()
assert capture(d.Body.Shape).digest()==sig
assert d.SheetMetalUnfold.Shape.isValid() and not d.SheetMetalUnfold.Shape.isNull()
A.closeDocument(d.Name)
print("PASS SYNTHETIC FOLD LINE",flush=True)
