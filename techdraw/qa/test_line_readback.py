from pathlib import Path
import tempfile
import unittest
from line_readback import inspect

T='''<svg xmlns="http://www.w3.org/2000/svg"><g id="GEOM-VISIBLE"><line x2="20" stroke-width=".4"/></g>
<g id="DIMENSIONS"><line x2="18" stroke-width=".18"/></g>
<g id="GEOM-HIDDEN"><line x2="14" stroke-width=".18" stroke-dasharray="3.6 .9"/></g>
<g id="GEOM-CENTER"><line x2="14" stroke-width=".18" stroke-dasharray="5.715 .95 .95 .95"/></g></svg>'''

class LineKind(unittest.TestCase):
    def read(self,text):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'x.svg';f.write_text(text)
            return inspect(f)
    def test_correct_line_kinds(self):self.assertTrue(self.read(T)['passed'])
    def test_centerline_accidentally_solid(self):
        report=self.read(T.replace('stroke-dasharray="5.715 .95 .95 .95"',''))
        self.assertIn('LINE02',[x['code'] for x in report['violations']])
    def test_dimension_became_dashed(self):
        report=self.read(T.replace('x2="18" stroke-width=".18"','x2="18" stroke-width=".18" stroke-dasharray="7 2"'))
        self.assertFalse(report['passed'])
    def test_dimension_as_thick_as_outline(self):
        report=self.read(T.replace('x2="18" stroke-width=".18"','x2="18" stroke-width=".4"'))
        self.assertIn('LINE04',[x['code'] for x in report['violations']])
