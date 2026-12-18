import json,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from generate_series import render
from series_formats import FORMATS
from svg_elements import SVG,FC,THICK,THIN,FONT
from title_block import TITLE_HEIGHT,TITLE_WIDTH
from drawing_frame import W,H,DRAWING,PAGE

root=Path(__file__).parent
for name,s in FORMATS.items():
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        render(s,out,{})
        prefix=s.prefix
        for candidate in out.iterdir():
            assert candidate.read_bytes()==(root/"svg"/candidate.name).read_bytes()
        p=json.loads((out/f"{prefix}_Placement.json").read_text())
        assert p["page_origin"]=="lower_left" and p["sheet_size"]==[s.width,s.height]
        assert p["title_block"]=={"lower_left":[round(s.inner_svg[2]-TITLE_WIDTH,3),s.bottom_margin],
                                  "width":TITLE_WIDTH,"height":TITLE_HEIGHT}
        def read(suffix):
            return ET.parse(out/f"{prefix}_{suffix}.svg").getroot()
        page=read("TechDraw")
        assert [page.get("width"),page.get("height")]==[f"{s.width}mm",f"{s.height}mm"]
        assert [e.get("id") for e in page]==["drawing-frame","auxiliary-fields","title-block"]
        def rectangle(group, offset=0):
            lines=list(group.iter(f"{{{SVG}}}line"))
            l,t=float(lines[offset].get("x1")),float(lines[offset].get("y1"))
            r,b=float(lines[offset+1].get("x2")),float(lines[offset+1].get("y2"))
            return l,t,r,b
        for offsets,ref in ((0,PAGE),(4,DRAWING)):
            l,t,r,b=rectangle(page[0],offsets)
            assert (l,t,round(r-s.width+W,3),round(b-s.height+H,3))==ref

        for suf,g in [("Frame","drawing-frame"),("Auxiliary","auxiliary-fields"),("TitleBlock","title-block")]:
            assert [e.get("id") for e in read(suf)]==[g]
        title=page[2]
        assert all(float(e.get("stroke-width"))==THICK for e in title.iter(f"{{{SVG}}}line"))
        texts=list(page.iter(f"{{{SVG}}}text"))
        keys=[e.get(f"{{{FC}}}editable") for e in texts if e.get(f"{{{FC}}}editable")]
        assert len(keys)==len(set(keys))==58
        assert any("".join(e.itertext())==name for e in page[1].iter(f"{{{SVG}}}text"))
        for e in texts:
            x0,y0,x1,y1=map(float,e.get("data-cell").split())
            assert 0<=x0<x1<=s.width and 0<=y0<y1<=s.height
            assert abs(float(e.get("x"))-(x0+x1)/2)<.001
            assert e.get("font-family")==FONT and e.get("text-anchor")=="middle"
            assert float(e.get("font-size"))==(5 if e.get("id") in {"company_line_1","company_line_2"} else 3.5)
        widths={round(float(e.get("y1")),3):float(e.get("stroke-width"))
                for e in page[1].iter(f"{{{SVG}}}line") if e.get("y1")==e.get("y2") and float(e.get("x1"))==s.outer_svg[0]}
        assert widths[round(s.inner_svg[3]-13,3)]==THIN
        assert widths[round(s.inner_svg[3]-7,3)]==THICK
        assert not any(abs(float(e.get("y1"))-float(e.get("y2")))<0.0001 and
                       abs(float(e.get("y1"))-(s.inner_svg[3]-(291.380-259.080)))<.001
                       for e in title.iter(f"{{{SVG}}}line"))
        print(f"{name}: {s.width} × {s.height} mm, 58 unique fields, styles and anchors correct")
