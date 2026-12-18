import subprocess,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from svg_elements import FC,SVG,FONT,TEXT_HEIGHT

ROOT=Path(__file__).parent
PREFIX="A4_Portrait_"
edit=f"{{{FC}}}editable"

def load(folder,name):
    return ET.parse(folder/f"{PREFIX}{name}.svg").getroot()

with tempfile.TemporaryDirectory() as d:
    out=Path(d)
    subprocess.run([sys.executable,str(ROOT/"generate.py"),"--out",d],check=True)
    names={"Frame":["drawing-frame"],"TitleBlock":["title-block"],
           "Auxiliary":["auxiliary-fields"],
           "TechDraw":["drawing-frame","auxiliary-fields","title-block"]}
    for name,groups in names.items():
        s=load(out,name)
        assert [g.get("id") for g in s]==groups
        assert [s.get("width"),s.get("height"),s.get("viewBox")]==["210mm","297mm","0 0 210 297"]
        if name in {"Auxiliary","TechDraw"}:
            aux=next(g for g in s if g.get("id")=="auxiliary-fields")
            rules={float(e.get("y1")):float(e.get("stroke-width"))
                   for e in aux.iter(f"{{{SVG}}}line")
                   if e.get("y1")==e.get("y2") and e.get("x1")=="0.423" and e.get("x2")=="25.315"}
            assert rules[278.426]==.169 and rules[284.438]==.381
        keys=[e.get(edit) for e in s.iter() if e.get(edit)]
        for el in s.iter(f"{{{SVG}}}line"):
            assert not (float(el.get("y1"))==259.08 and float(el.get("y2"))==259.08), "Material cell must have no short rule."
        for e in s.iter(f"{{{SVG}}}text"):
            size=5.0 if e.get("id") in {"company_line_1","company_line_2"} else TEXT_HEIGHT
            assert e.get("font-family")==FONT and float(e.get("font-size")) == size
            assert e.get("text-anchor")=="middle"
            x0,y0,x1,y1=map(float,e.get("data-cell").split())
            assert abs(float(e.get("x"))-(x0+x1)/2)<0.0001
            assert min(abs(float(e.get("y"))-(y0+y1)/2-size*k) for k in (.31,.335))<0.0001
        assert len(keys)==len(set(keys))
        assert (out/f"{PREFIX}{name}.svg").read_bytes()==(ROOT/"svg"/f"{PREFIX}{name}.svg").read_bytes()
    assert FONT=="HYSWLongFangSong" and TEXT_HEIGHT==3.5
    base=load(out,"TechDraw")
    assert len([e for e in base.iter() if e.get(edit)])==58
    v=out/"values.json"
    v.write_text('{"part_name":"零件 A&B <示例>"}',encoding="utf-8")
    subprocess.run([sys.executable,str(ROOT/"generate.py"),"--values",str(v),"--out",d],check=True)
    v=next(e for e in load(out,"TechDraw").iter() if e.get(edit)=="part_name")
    assert v.find(f"{{{SVG}}}tspan").text=="零件 A&B <示例>"
print("A4 portrait: dimensions, components, 58 unique editable fields, and sample override OK.")
