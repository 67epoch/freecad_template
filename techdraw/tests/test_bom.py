import sys,tempfile,unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import bom
from formats import FORMATS
from generate import render
from svg_elements import SVG,FC

class TestBom(unittest.TestCase):
    def test_csv_and_bottom_up_order(self):
        values=bom.read_csv(ROOT/"examples/bom-demo.csv")
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            bom.standalone(out/"bom.svg",12,values)
            root=ET.parse(out/"bom.svg").getroot()
            data={t.get(f"{{{FC}}}editable"):t for t in root.iter(f"{{{SVG}}}text")}
            self.assertEqual("".join(data["bom_01_name"].itertext()),"连接板")
            self.assertEqual("".join(data["bom_02_total_weight"].itertext()),"0.20")
            self.assertGreater(float(data["bom_01_name"].get("y")),
                               float(data["bom_12_name"].get("y")))
            self.assertEqual(len(data)-1,96)  # None is the fixed-label key.
    def test_defaults_and_fit(self):
        with tempfile.TemporaryDirectory() as d:
            spec=FORMATS["A4"]
            out=render(spec,d,{},bom_rows=12)
            self.assertEqual((out/"A4_Portrait_BOM_TechDraw.svg").read_bytes(),
                (ROOT/"templates/BOM/A4_Portrait_BOM_TechDraw.svg").read_bytes())
            self.assertEqual((out/"A4_Portrait_TechDraw.svg").read_bytes(),
                (ROOT/"templates/A4/A4_Portrait_TechDraw.svg").read_bytes())
            component=Path(d)/"bom.svg";bom.standalone(component)
            self.assertEqual(component.read_bytes(),(ROOT/"templates/BOM/BOM_12rows.svg").read_bytes())
            with self.assertRaises(ValueError):
                render(spec,d,{},bom_rows=90)
            with self.assertRaises(ValueError):
                bom.standalone(component,1,[{},{}])

if __name__=="__main__":
    unittest.main()
