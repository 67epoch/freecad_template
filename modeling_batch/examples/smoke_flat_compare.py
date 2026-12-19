"""Native comparison: equal size, area and perimeter can still hide a moved hole."""
import FreeCAD as A
import Part
from cad_batch.flat_compare import compare_developments

V=A.Vector
def blank(x=0.,y=0.,hole=16.):
    rect=Part.Wire(Part.makePolygon([V(x,y,0),V(x+80,y,0),V(x+80,y+45,0),V(x,y+45,0),V(x,y,0)]).Edges)
    circle=Part.Wire([Part.makeCircle(4.,V(x+hole,y+18,0))])
    return (rect,circle)

source=blank()
same_rot0=blank(32.,-12.)
assert compare_developments(source,same_rot0,align_lower_left=True).matches()
assert not compare_developments(source,same_rot0).matches()
shifted=compare_developments(source,blank(hole=28.),align_lower_left=True)
assert abs(shifted.perimeter_delta_mm)<1e-8 and shifted.outer_size_delta_mm==(0.,0.)
assert shifted.missing_mm2>50 and shifted.additional_mm2>50 and not shifted.matches()
try: compare_developments(source,blank(hole=1.))
except ValueError: pass
else: raise AssertionError("intersecting outside contour accepted")
second=Part.Wire([Part.makeCircle(3.,V(43.,24.,0))])
third=Part.Wire([Part.makeCircle(3.,V(52.,24.,0))])
assert compare_developments((*source,second),(second,*source)).matches()
assert not compare_developments((*source,second),(*source,third)).matches()
noisy=blank()
for w in noisy:w.translate(V(0.,0.,2e-7))
assert compare_developments(source,noisy).matches()
wrong_plane=blank()
for w in wrong_plane:w.translate(V(0.,0.,1e-4))
try: compare_developments(source,wrong_plane)
except ValueError: pass
else: raise AssertionError("non-XY plane accepted")
print("PASS NATIVE FLAT REGION COMPARISON",flush=True)

