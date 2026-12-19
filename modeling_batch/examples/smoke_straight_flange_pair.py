"""Run in FreeCAD's console with CAD_TEST_OUTPUT pointing to a fresh folder."""
from math import pi
from os import environ
from pathlib import Path

import FreeCAD as A
import Part
from cad_batch.modeling import Source
from cad_batch.native_reopen import verify_native_reopen
from cad_batch.signature import capture
from cad_batch.straight_flange_pair import Flange, StraightFlangePair, make_flange_pair

root = Path(environ["CAD_TEST_OUTPUT"])
src = Source("SYN", "A", "synthetic drawing", "aluminum")
for name, is_z, web, seam, t, rl, rr, sl, sr in (
    ("Opposite", True, 14, 64, 2, 2, 3, 12, 21),
    ("Same", False, 47, 25, 3, 4, 6, 31, 11),
):
    fname = root / f"{name}.FCStd"
    spec = StraightFlangePair(source=src, straight_web_mm=web, seam_mm=seam, thickness_mm=t,
                              left=Flange(radius_mm=rl, straight_mm=sl, inverted=is_z),
                              right=Flange(radius_mm=rr, straight_mm=sr))
    v = make_flange_pair(spec, fname)
    expected = seam * t * (web + sl + sr + (pi / 2) * (rl + rr + t))
    assert abs(v - expected) < 1e-6
    d = A.openDocument(str(fname))
    d.recompute()
    sh = d.Body.Shape
    assert sh.isValid() and sh.isClosed() and len(sh.Solids) == 1
    b = sh.optimalBoundingBox(False,False)
    assert abs(b.XLength - (web+rl+rr+2*t)) < 1e-7
    assert abs(b.YLength - seam) < 1e-7
    assert sorted(round(f.Surface.Radius, 6) for f in sh.Faces if isinstance(f.Surface, Part.Cylinder)) == sorted([rl,rl+t,rr,rr+t])
    assert d.getObject("SheetMetalUnfold") is None
    sig = capture(sh).digest()
    A.closeDocument(d.Name)
    verify_native_reopen(fname, expected_digest=sig,
                         features=("WebProfile", "SheetMetalBase", "LeftFlange", "RightFlange"))
    print("PASS", name, flush=True)

from cad_batch.features import obround
from dataclasses import replace
web=StraightFlangePair(source=src,straight_web_mm=30,seam_mm=85,thickness_mm=2,
                       left=Flange(radius_mm=3,straight_mm=8),right=Flange(radius_mm=3,straight_mm=8))
good=replace(web,web_cutouts=(obround((12,20),(18,20),width=7),))
v=make_flange_pair(good,root/"Slotted.FCStd")
reference=85*2*(30+16+(pi/2)*8)-2*(6*7+pi*3.5**2)
assert abs(v-reference)<1e-6
bad=replace(web,web_cutouts=(obround((1,20),(7,20),width=7),))
try:
    make_flange_pair(bad,root/"Rejected.FCStd")
except ValueError:
    pass
else:
    raise AssertionError("cutout crossing bend tangency was accepted")
print("PASS WEB CUTOUTS AND BEND KEEPOUT",flush=True)
