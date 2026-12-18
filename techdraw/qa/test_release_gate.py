import json
from pathlib import Path
import tempfile
import unittest
from release_gate import validate_release

CENTER='<line x1="3" y1="5" x2="17" y2="5" stroke-dasharray="5 1 1 1" stroke-width=".18" data-view="front" data-center-role="hole-row"/>'
SVG=f'''<svg xmlns="http://www.w3.org/2000/svg">
<g id="GEOM-CENTER">{CENTER}</g>
<g id="GEOM-VISIBLE"><polyline points="0,0 20,0 20,10 0,10 0,0"/></g>
<g id="DIMENSIONS">
<line data-role="witness" data-dimension-id="1" data-anchor="0,0" x1="0" y1="0" x2="-3" y2="0"/>
<line data-role="rail" data-dimension-id="1" x1="-3" y1="0" x2="-3" y2="10"/>
<text><tspan>2×C1</tspan></text>
</g><g id="ANN-REQUIREMENT"><text>技术要求</text><text>1.样例。</text></g></svg>'''

class ReleaseRegression(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for p in ('SVG','PDF','FCStd','源码'):(self.root/p).mkdir()
        self.svg=self.root/'SVG/test.svg';self.svg.write_text(SVG)
        (self.root/'PDF/test.pdf').write_bytes(b'%PDF fixture')
        (self.root/'FCStd/test.FCStd').write_bytes(b'fixture')
        def out(name,obj):(self.root/name).write_text(json.dumps(obj,ensure_ascii=False))
        out('源码/requirements_by_drawing.json',{'test':['样例。']})
        out('dimension_audit.json',{'test':dict(anchor_count=1,max_anchor_gap_mm=0,dimension_crossings=0)})
        out('checks_v1.json',dict(checks_version='1.0.0',pages=[dict(code='test',drawing='test',paper_units='mm',origin='upper-left',
            hole_rows=[dict(view='front',orientation='horizontal',centers=[[5,5],[15,5]],axis_segment=[[3,5],[17,5]])],
            symmetry_axes=[],slots=[],not_applicable={'symmetry_axes':'示例没有强制对称轴','slots':'示例无长圆槽'},repeated_features=[dict(view='front',kind='C',
            value_mm=1,label='2×C1',members=[dict(id='A'),dict(id='B')],basis='independent sample')] )]))
    def alter(self,a,b,code):
        self.svg.write_text(SVG.replace(a,b))
        r=validate_release(self.root);self.assertFalse(r['passed']);self.assertIn(code,[v['code'] for v in r['violations']])
    def test_valid_artifacts(self): self.assertTrue(validate_release(self.root)['passed'])
    def test_missing_from_actual_svg_despite_cad_report(self): self.alter(CENTER,'','R033')
    def test_actual_text_multiplier_wrong(self): self.alter('2×C1','C1','R053')
    def test_rejected_anchor(self): self.alter('data-anchor="0,0"','data-anchor="2,2"','R011')
    def test_requirements_text_rewrite_rejected(self): self.alter('1.样例。','1.改写。','R061')
    def test_extension_owner_missing(self): self.alter('data-role="witness" data-dimension-id="1"','data-role="witness"','R020')
    def test_rendered_dimension_paths_cross(self):
        self.alter('<text><tspan>2×C1</tspan></text>',
                   '<line data-role="rail" data-dimension-id="2" x1="-5" y1="5" x2="-1" y2="5"/> <text><tspan>2×C1</tspan></text>','R021')

if __name__=='__main__':unittest.main()
