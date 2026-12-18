#!/usr/bin/env python3
"""One entry point for the combined SVG, individual layers and placement JSON."""
import argparse,json
from pathlib import Path
from formats import FORMATS
from svg_elements import sheet,write
import drawing_frame,auxiliary_fields,title_block

PROJECT=Path(__file__).resolve().parents[1]

def render(spec,out,values,anchor_override=None):
    folder=Path(out)/spec.name
    folder.mkdir(parents=True,exist_ok=True)
    size=(spec.width,spec.height)
    native=(round(spec.inner_svg[2]-title_block.TITLE_WIDTH,3),spec.bottom_margin)
    anchor=native if anchor_override is None else anchor_override
    def title(root,standalone=False):
        return title_block.build(root,values,standalone,anchor,paper_size=size,
            native_anchor=native,left_on_frame=spec.name=="A4")
    def frame(root):
        return drawing_frame.build(root,spec)
    def auxiliary(root):
        return auxiliary_fields.build(root,spec,values)
    for suffix,builders in {
        "TechDraw":(frame,auxiliary,title), "Frame":(frame,),
        "Auxiliary":(auxiliary,), "TitleBlock":(lambda root:title(root,True),)
    }.items():
        root=sheet(*size)
        for build in builders:
            build(root)
        write(root,folder/f"{spec.prefix}_{suffix}.svg")
    payload={"unit":"mm","page_origin":"lower_left","x_axis":"right","y_axis":"up",
             "sheet_size":size,"title_block":{"lower_left":anchor,
                 "width":title_block.TITLE_WIDTH,"height":title_block.TITLE_HEIGHT}}
    (folder/f"{spec.prefix}_Placement.json").write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")
    return folder

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--format",choices=[*FORMATS,"all"],default="all")
    p.add_argument("--out",type=Path,default=PROJECT/"templates")
    p.add_argument("--values",type=Path,help="UTF-8 JSON, keys and values are strings")
    p.add_argument("--title-anchor",nargs=2,type=float,metavar=("X_MM","Y_MM"))
    a=p.parse_args()
    if a.title_anchor and a.format=="all":
        p.error("--title-anchor requires a single --format")
    try:
        values=json.loads(a.values.read_text(encoding="utf-8")) if a.values else {}
        if not isinstance(values,dict) or not all(isinstance(v,str) for v in values.values()):
            p.error("--values must be a JSON object with string values")
        for name in FORMATS if a.format=="all" else [a.format]:
            render(FORMATS[name],a.out,values,tuple(a.title_anchor) if a.title_anchor else None)
    except (ValueError,OSError) as e:
        p.error(str(e))

if __name__=="__main__":
    main()
