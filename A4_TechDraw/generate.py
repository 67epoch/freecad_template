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
    opts=p.parse_args()
    v=json.loads(opts.values.read_text(encoding="utf-8")) if opts.values else {}
    if not isinstance(v,dict) or not all(isinstance(x,str) for x in v.values()):
        p.error("--values must be a JSON object with string values")
    opts.out.mkdir(parents=True,exist_ok=True)
    def make(name,*builders):
        d=sheet(frame.W,frame.H)
        for build in builders: build(d)
        write(d,opts.out/name)
    make("A4_Portrait_TechDraw.svg",frame.build,lambda d:auxiliary_fields.build(d,v),lambda d:title_block.build(d,v))
    make("A4_Portrait_Frame.svg",frame.build)
    make("A4_Portrait_TitleBlock.svg",lambda d:title_block.build(d,v,True))
    make("A4_Portrait_Auxiliary.svg",lambda d:auxiliary_fields.build(d,v))
if __name__=="__main__": main()
