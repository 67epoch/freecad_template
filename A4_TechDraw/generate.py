#!/usr/bin/env python3
"""Generate a TechDraw-composed SVG and its individually reusable pieces."""
import argparse,json
from pathlib import Path
from svg_elements import sheet,write
import drawing_frame as frame
import title_block, auxiliary_fields

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path(__file__).parent/"svg")
    p.add_argument("--values",type=Path,help="UTF-8 JSON of named editable fields")
    p.add_argument("--title-anchor",nargs=2,type=float,metavar=("X_MM","Y_MM"),
                   help="Title block lower-left anchor relative to A4 paper lower-left")
    opts=p.parse_args()
    anchor=tuple(opts.title_anchor) if opts.title_anchor else title_block.TITLE_PAPER_ANCHOR
    x,y=anchor
    if not (0<=x<=frame.W-title_block.TITLE_WIDTH and 0<=y<=frame.H-title_block.TITLE_HEIGHT):
        p.error("the title block must fit inside A4 paper")
    v=json.loads(opts.values.read_text(encoding="utf-8")) if opts.values else {}
    if not isinstance(v,dict) or not all(isinstance(x,str) for x in v.values()):
        p.error("--values must be a JSON object with string values")
    opts.out.mkdir(parents=True,exist_ok=True)
    def make(name,*builders):
        d=sheet(frame.W,frame.H)
        for build in builders: build(d)
        write(d,opts.out/name)
    make("A4_Portrait_TechDraw.svg",frame.build,lambda d:auxiliary_fields.build(d,v),lambda d:title_block.build(d,v,anchor=anchor))
    make("A4_Portrait_Frame.svg",frame.build)
    make("A4_Portrait_TitleBlock.svg",lambda d:title_block.build(d,v,standalone=True,anchor=anchor))
    make("A4_Portrait_Auxiliary.svg",lambda d:auxiliary_fields.build(d,v))
    manifest={
        "unit":"mm","page_origin":"lower_left","x_axis":"right","y_axis":"up",
        "sheet_size":[frame.W,frame.H],
        "title_block":{"lower_left":anchor,"width":title_block.TITLE_WIDTH,
                       "height":title_block.TITLE_HEIGHT}
    }
    (opts.out/"A4_Portrait_Placement.json").write_text(
        json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
