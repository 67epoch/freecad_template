import subprocess,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from svg_elements import FC,SVG,FONT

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
        keys=[e.get(edit) for e in s.iter() if e.get(edit)]
        for el in s.iter(f"{{{SVG}}}line"):
            assert not (float(el.get("y1"))==259.08 and float(el.get("y2"))==259.08), "Material cell must have no short rule."
        assert all(e.get("font-family")==FONT for e in s.iter(f"{{{SVG}}}text"))
        assert len(keys)==len(set(keys))
        assert (out/f"{PREFIX}{name}.svg").read_bytes()==(ROOT/"svg"/f"{PREFIX}{name}.svg").read_bytes()
    assert FONT=="HYSWLongFangSong"
    base=load(out,"TechDraw")
    assert len([e for e in base.iter() if e.get(edit)])==58
    v=out/"values.json"
    v.write_text('{"part_name":"零件 A&B <示例>"}',encoding="utf-8")
    subprocess.run([sys.executable,str(ROOT/"generate.py"),"--values",str(v),"--out",d],check=True)
    v=next(e for e in load(out,"TechDraw").iter() if e.get(edit)=="part_name")
    assert v.find(f"{{{SVG}}}tspan").text=="零件 A&B <示例>"
print("A4 portrait: dimensions, components, 58 unique editable fields, and sample override OK.")
