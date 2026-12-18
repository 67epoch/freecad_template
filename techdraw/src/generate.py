#!/usr/bin/env python3
"""One entry point for the combined SVG, individual layers and placement JSON."""
import argparse,json
from pathlib import Path
from formats import FORMATS
from svg_elements import sheet,write
import drawing_frame,auxiliary_fields,title_block,bom

PROJECT=Path(__file__).resolve().parents[1]

def render(spec,out,values,anchor_override=None,*,bom_rows=0,bom_values=()):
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
    if bom_rows:
        if (anchor[0]<spec.inner_svg[0] or anchor[0]+bom.WIDTH>spec.inner_svg[2]+.001 or
                spec.height-anchor[1]-title_block.TITLE_HEIGHT-bom_rows*bom.ROW-bom.HEADER
                <spec.inner_svg[1]):
            raise ValueError(f"{spec.name} 明细表超出内框：请减少行数或调整标题栏位置")
        full=sheet(*size)
        frame(full)
        auxiliary(full)
        title(full)
        bom.build(full,anchor[0],spec.height-anchor[1]-title_block.TITLE_HEIGHT,
                  bom_rows,bom_values,attach_bottom=True,
                  attach_right=abs(anchor[0]+bom.WIDTH-spec.inner_svg[2])<.001)
        write(full,folder/f"{spec.prefix}_BOM_TechDraw.svg")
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
    p.add_argument("--bom-rows",type=int,help="Add an optional BOM with this many rows")
    p.add_argument("--bom-csv",type=Path,help="Optional UTF-8 BOM source")
    a=p.parse_args()
    if a.title_anchor and a.format=="all":
        p.error("--title-anchor requires a single --format")
    try:
        values=json.loads(a.values.read_text(encoding="utf-8")) if a.values else {}
        if not isinstance(values,dict) or not all(isinstance(v,str) for v in values.values()):
            p.error("--values must be a JSON object with string values")
        detail=bom.read_csv(a.bom_csv) if a.bom_csv else ()
        n=a.bom_rows if a.bom_rows is not None else (max(1,len(detail)) if a.bom_csv else 0)
        if (a.bom_rows is not None and n<1) or len(detail)>n:
            p.error("BOM 行数至少为 1，且不能少于 CSV 条目数")
        for name in FORMATS if a.format=="all" else [a.format]:
            render(FORMATS[name],a.out,values,tuple(a.title_anchor) if a.title_anchor else None,
                   bom_rows=n,bom_values=detail)
        folder=a.out/"BOM"
        folder.mkdir(parents=True,exist_ok=True)
        bom.standalone(folder/f"BOM_{n or bom.DEFAULT_ROWS:02d}rows.svg",n or bom.DEFAULT_ROWS,detail)
    except (ValueError,OSError) as e:
        p.error(str(e))

if __name__=="__main__":
    main()
