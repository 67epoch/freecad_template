#!/usr/bin/env python3
"""Generate A0–A3 landscape templates using the approved A4 title block."""
import argparse,json
from pathlib import Path
from svg_elements import node,line,THIN,THICK,sheet,write
from title_block import build as title, TITLE_WIDTH,TITLE_HEIGHT
import landscape_auxiliary
from series_formats import FORMATS

def frame(root,spec):
    g=node(root,"g",id="drawing-frame")
    for (l,t,r,b),weight in (
        ((.5,.5,spec.width-.5,spec.height-.5),THIN),
        (spec.inner_svg,THICK),
    ):
        for segment in ((l,t,r,t),(r,t,r,b),(r,b,l,b),(l,b,l,t)):
            line(g,*segment,weight)
    return g

def render(spec,out,values,anchor_override=None):
    out.mkdir(parents=True,exist_ok=True)
    paper_size=(spec.width,spec.height)
    native=(round(spec.inner_svg[2]-TITLE_WIDTH,3),spec.clearance)
    anchor=native if anchor_override is None else anchor_override
    def build_title(root,standalone=False):
        return title(root,values,standalone,anchor,
                     paper_size=paper_size,native_anchor=native,left_on_frame=False)
    def make(name,*builders):
        root=sheet(*paper_size)
        for builder in builders:builder(root)
        write(root,out/f"{spec.prefix}_{name}.svg")
    build_frame=lambda d:frame(d,spec)
    build_aux=lambda d:landscape_auxiliary.build(d,spec,values)
    make("TechDraw",build_frame,build_aux,build_title)
    make("Frame",build_frame)
    make("Auxiliary",build_aux)
    make("TitleBlock",lambda root:build_title(root,True))
    (out/f"{spec.prefix}_Placement.json").write_text(json.dumps({
       "unit":"mm","sheet_size":paper_size,"page_origin":"lower_left",
       "x_axis":"right","y_axis":"up","basis":spec.basis,
       "title_block":{"lower_left":anchor,"width":TITLE_WIDTH,"height":TITLE_HEIGHT},
    },indent=2)+"\n",encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--format",choices=[*FORMATS,"all"],default="all")
    p.add_argument("--out",type=Path,default=Path(__file__).parent/"svg")
    p.add_argument("--values",type=Path)
    p.add_argument("--title-anchor",type=float,nargs=2,metavar=("X_MM","Y_MM"))
    a=p.parse_args()
    if a.title_anchor and a.format=="all":
        p.error("--title-anchor requires a single --format")
    values=json.loads(a.values.read_text(encoding="utf-8")) if a.values else {}
    if not isinstance(values,dict) or not all(isinstance(v,str) for v in values.values()):
        p.error("--values must be a JSON object with string values")
    names=list(FORMATS) if a.format=="all" else [a.format]
    for n in names:
        render(FORMATS[n],a.out,values,tuple(a.title_anchor) if a.title_anchor else None)
if __name__=="__main__":main()
