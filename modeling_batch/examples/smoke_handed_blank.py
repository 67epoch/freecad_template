"""Check two independently rebuilt native blanks across the declared mirror plane."""
import FreeCAD as A
from SheetMetalBaseCmd import SMBaseBend
from cad_batch.handed_blank import reflect_blank_x
from cad_batch.modeling import Circle,Figure,_sketch,polygon
from cad_batch.native_fold import FoldLine,fold_on_blank_top

V=A.Vector
blank=Figure(polygon(((0,0),(40,0),(40,20),(0,20))),(),(Circle((7,4),2),Circle((31,11),1.5)))
bend=FoldLine(name="Return",ends=((14,-3),(14,23)),inner_radius_mm=2,angle_deg=90,k_ansi=.5,
              basis="synthetic bend allowance",position="middle",move_other_side=False,reverse_normal=True)
mirrored, right_bends=reflect_blank_x(blank,(bend,),axis_x_mm=20,basis="synthetic paired drawing")
results=[]
for recipe,b in ((blank,bend),(mirrored,right_bends[0])):
    doc=A.newDocument("Handed")
    try:
        body=doc.addObject("PartDesign::Body","Body")
        s=_sketch(body,"BlankProfile",recipe);doc.recompute()
        base=body.newObject("PartDesign::FeaturePython","SheetMetalBase")
        SMBaseBend(base,s);base.Thickness=2;doc.recompute()
        fold_on_blank_top(doc,body,b)
        results.append(body.Shape.copy())
    finally:
        A.closeDocument(doc.Name)
left,right=results
candidate=left.mirror(V(20,0,0),V(1,0,0))
delta=candidate.cut(right).Volume+right.cut(candidate).Volume
assert delta<1e-5,delta
print("HANDED_NATIVE_PASS",delta,flush=True)
