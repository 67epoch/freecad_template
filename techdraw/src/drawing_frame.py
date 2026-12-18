"""Paper and drawing outlines shared by every format."""
from svg_elements import node,line,THIN,THICK

def build(root,spec):
    g=node(root,"g",id="drawing-frame")
    for (l,t,r,b),weight in ((spec.outer_svg,THIN),(spec.inner_svg,THICK)):
        for segment in ((l,t,r,t),(r,t,r,b),(r,b,l,b),(l,b,l,t)):
            line(g,*segment,weight)
    return g
