import json,sys,tempfile,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from formats import FORMATS,A4_FRAME,A4_PAGE,A4_SIZE
from generate import render
from paper_coordinates import to_svg
from svg_elements import SVG,FC,FONT,THICK,THIN

NS=lambda element:f"{{{SVG}}}{element}"
EDIT=f"{{{FC}}}editable"

class TestTemplates(unittest.TestCase):
    def test_series(self):
        self.assertEqual(list(FORMATS),["A1","A2","A3","A4"])
        self.assertEqual(to_svg(0,0,297),(0,297))
        with tempfile.TemporaryDirectory() as tmp:
            for name,spec in FORMATS.items():
                with self.subTest(name):
                    out=render(spec,tmp,{})
                    for path in out.iterdir():
                        self.assertEqual(path.read_bytes(),(ROOT/"templates"/name/path.name).read_bytes())
                    def read(suffix):
                        return ET.parse(out/f"{spec.prefix}_{suffix}.svg").getroot()
                    page=read("TechDraw")
                    self.assertEqual((page.get("width"),page.get("height")),
                                     (f"{spec.width}mm",f"{spec.height}mm"))
                    self.assertEqual([g.get("id") for g in page],
                        ["drawing-frame","auxiliary-fields","title-block"])
                    manifest=json.loads((out/f"{spec.prefix}_Placement.json").read_text())
                    self.assertEqual(manifest["page_origin"],"lower_left")
                    self.assertEqual(manifest["title_block"]["width"],179.240)
                    self.assertEqual(manifest["title_block"]["height"],69.723)
                    for i,expected in ((0,A4_PAGE),(4,A4_FRAME)):
                        ln=list(page[0].iter(NS("line")))
                        r=(float(ln[i].get("x1")),float(ln[i].get("y1")),
                           round(float(ln[i+1].get("x2"))-spec.width+A4_SIZE[0],3),
                           round(float(ln[i+1].get("y2"))-spec.height+A4_SIZE[1],3))
                        self.assertEqual(r,expected)
                    title=read("TitleBlock")[0]
                    self.assertTrue(all(float(e.get("stroke-width"))==THICK for e in title.iter(NS("line"))))
                    y_floor=spec.inner_svg[3]
                    internal_rule=y_floor-(291.380-259.080)
                    self.assertFalse(any(abs(float(e.get("y1"))-float(e.get("y2")))<.001 and
                        abs(float(e.get("y1"))-internal_rule)<.001 for e in title.iter(NS("line"))))
                    archive={round(float(e.get("y1")),3):float(e.get("stroke-width"))
                        for e in page[1].iter(NS("line")) if e.get("y1")==e.get("y2")
                        and float(e.get("x1"))==spec.outer_svg[0]}
                    thin,thick=(278.426,284.438) if name=="A4" else (
                        round(y_floor-13,3),round(y_floor-7,3))
                    self.assertEqual((archive[thin],archive[thick]),(THIN,THICK))
                    texts=list(page.iter(NS("text")))
                    keys=[e.get(EDIT) for e in texts if e.get(EDIT)]
                    self.assertEqual(len(keys),58)
                    self.assertEqual(len(keys),len(set(keys)))
                    for e in texts:
                        x0,y0,x1,y1=map(float,e.get("data-cell").split())
                        self.assertAlmostEqual(float(e.get("x")),(x0+x1)/2,places=3)
                        self.assertEqual(e.get("font-family"),FONT)
                        self.assertEqual(e.get("text-anchor"),"middle")
                        self.assertEqual(float(e.get("font-size")),5 if e.get("id") in
                                         {"company_line_1","company_line_2"} else 3.5)

    def test_custom_title_anchor(self):
        spec=FORMATS["A4"]
        with tempfile.TemporaryDirectory() as tmp:
            out=render(spec,tmp,{"part_name":"样品 A&B <示例>"},(24.315,7.62))
            p=ET.parse(out/"A4_Portrait_TechDraw.svg").getroot()
            self.assertEqual(p[2].get("data-paper-anchor-mm"),"24.315 7.62")
            part=p.find(f".//{NS('text')}[@id='part_name']")
            self.assertEqual("".join(part.itertext()),"样品 A&B <示例>")

if __name__=="__main__":
    unittest.main()
