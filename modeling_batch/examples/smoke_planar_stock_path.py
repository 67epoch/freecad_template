"""Synthetic stock path checks: shared section, plane trimming, and circular run."""
import math
import FreeCAD as A, Part
from cad_batch.planar_stock_path import circular_piece, straight_miter_piece

V = A.Vector
outer = Part.Face(Part.makePolygon([V(-5,-3,0), V(5,-3,0), V(5,3,0), V(-5,3,0), V(-5,-3,0)]))
hole = Part.Face(Part.Wire([Part.makeCircle(1, V(0,0,0))]))
section = outer.cut(hole).Faces[0]
area = 60-math.pi
straight = straight_miter_piece(section,(15,0),(15,30))
assert abs(straight.Volume-area*30) < 1e-7
# End plane through the stock centroid keeps volume while changing the end edge.
miter = straight_miter_piece(section,(15,0),(15,30),end_normal=(1,2))
assert abs(miter.Volume-area*30) < 1e-7
assert abs(miter.BoundBox.YMax-32.5) < 1e-7
arc = circular_piece(section,(0,0),30,0,math.pi/2)
assert abs(arc.Volume-area*30*math.pi/2) < 1e-7
cw = circular_piece(section,(0,0),30,0,-math.pi/2)
assert abs(cw.Volume-arc.Volume) < 1e-7 and cw.BoundBox.YMax < 1e-7
for case in (
    lambda: straight_miter_piece(section,(0,0),(0,0)),
    lambda: straight_miter_piece(section,(0,0),(0,10),start_normal=(1,0)),
    lambda: circular_piece(section,(0,0),2.,0,math.pi/2),
):
    try:
        case()
    except ValueError:
        continue
    raise AssertionError("unsupported stock path accepted")
print("PASS SHARED STOCK PATH: STRAIGHT, MITER, BOTH ARC DIRECTIONS, BAD INPUT",flush=True)
