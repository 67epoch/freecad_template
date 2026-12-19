"""Run in FreeCAD's Python, against a stock coupon without proprietary drawings."""
import FreeCAD as A
import Part
from cad_batch.bend_preflight import audit_bend_slice

V = A.Vector
stock = Part.makeBox(40., 60., 1.5)
top = next(f for f in stock.Faces if f.normalAt(0,0).z > .99)
axis = Part.makeLine(V(-1.,30.,1.5), V(41.,30.,1.5))
baseline = audit_bend_slice(stock, top, axis, 1.5)
assert baseline.status == "partitioned", baseline

# Extra material bridges the bend plane above the sheet while leaving the
# supporting bottom face perfectly planar.
bridge = Part.makeBox(5., 10., .25, V(1.,25.,1.5))
model = stock.fuse(bridge).removeSplitter()
bottom = next(f for f in model.Faces if f.normalAt(0,0).z < -.99)
axis = Part.makeLine(V(-1.,30.,0), V(41.,30.,0))
test = audit_bend_slice(model, bottom, axis, 1.5)
assert test.status == "corner_bridge" and abs(test.section_depth_mm-1.75)<1e-8, test
print("PASS BEND PREFLIGHT: nominal 2 pieces; bridged 1/2 pieces, section 1.75 mm.")
