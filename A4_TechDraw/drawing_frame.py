"""Paper rim and drawing area only. No signoff, labels or drawing fields."""
from svg_elements import node, line, THICK

# Sample PDF registration, A4 portrait. The reference positions below are
# expressed in millimetres after converting from PDF points.
W, H = 210, 297
PAGE = (.423, .593, 209.550, 296.376)
DRAWING = (25.315, 5.588, 204.555, 291.380)

def build(root):
    g = node(root, "g", id="drawing-frame")
    for box, width in ((PAGE, .169), (DRAWING, THICK)):
        x,y,r,b = box
        for pts in ((x,y,r,y),(r,y,r,b),(r,b,x,b),(x,b,x,y)):
            line(g,*pts,width)
    return g
