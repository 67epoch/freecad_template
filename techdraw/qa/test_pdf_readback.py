import shutil
import subprocess
from pathlib import Path
import unittest
import tempfile

import fitz

try:
    from .pdf_readback import audit
    from .visual_clearance import font_family_verified
except ImportError:
    from pdf_readback import audit
    from visual_clearance import font_family_verified

SVG='''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
<g id="DIMENSIONS">
<text x="40" y="48" font-family="DejaVu Sans" font-size="3.5" data-dimension-id="1">23</text>
<text x="110" y="92" font-family="DejaVu Sans" font-size="3.5"
 transform="rotate(-90 110 92)" data-dimension-id="2">15</text>
<text x="110" y="100" font-family="DejaVu Sans" font-size="3.5" data-dimension-id="3">23</text>
</g><g id="ANN-REQUIREMENT">
<text x="44" y="190" font-family="DejaVu Sans" font-size="3.5">1. DEBURR.</text>
</g></svg>'''

@unittest.skipUnless(shutil.which('inkscape') and shutil.which('fc-match') and font_family_verified('DejaVu Sans'),
                     'requires Inkscape and a measurable DejaVu Sans fixture font')
class PDFReadbackTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.d=Path(self.tmp.name)
        self.source=self.d/'reference.svg'
        self.source.write_text(SVG,encoding='utf8')
    def tearDown(self):self.tmp.cleanup()
    def render(self,text,stem='sample'):
        f=self.d/(stem+'.svg');p=self.d/(stem+'.pdf')
        f.write_text(text,encoding='utf8')
        subprocess.run(['inkscape',str(f),'--export-filename='+str(p)],check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return p
    def codes(self,report):return [v['code'] for v in report['violations']]
    def test_rendered_pdf_text_positions_rotation_and_fonts(self):
        actual=self.render(SVG)
        r=audit(self.source,actual,required_fonts=['DejaVu Sans'])
        self.assertTrue(r['passed'],r)
        self.assertEqual(r['matched_label_count'],4)
    def test_old_pdf_same_label_and_font_but_wrong_position(self):
        old=self.render(SVG.replace('x="40" y="48"','x="52" y="48"'))
        r=audit(self.source,old,required_fonts=['DejaVu Sans'])
        self.assertFalse(r['passed'])
        self.assertEqual(self.codes(r),['PDF04'])
        self.assertEqual(r['violations'][0]['dimension_id'],'1')
    def test_wrong_rotation_is_not_an_exact_text_match(self):
        altered=self.render(SVG.replace('rotate(-90 110 92)','rotate(90 110 92)'))
        r=audit(self.source,altered)
        self.assertEqual(self.codes(r),['PDF04'])
        self.assertEqual(r['violations'][0]['dimension_id'],'2')
    def test_large_numeric_label_does_not_supply_substring(self):
        altered=self.render(SVG.replace('>23</text>','>123</text>'))
        r=audit(self.source,altered)
        self.assertEqual(self.codes(r).count('PDF03'),2)
    def test_one_pdf_label_cannot_supply_two_expected_labels(self):
        actual=self.render(SVG)
        dup=SVG.replace('data-dimension-id="1">23</text>',
                        'data-dimension-id="1">23</text>'
                        '<text x="40" y="48.1" font-family="DejaVu Sans" font-size="3.5" '
                        'data-dimension-id="4">23</text>')
        self.source.write_text(dup,encoding='utf8')
        r=audit(self.source,actual)
        self.assertEqual((r['matched_label_count'],r['expected_label_count']),(4,5))
        self.assertEqual(self.codes(r),['PDF04'])
    def test_wrong_paper_double_page_and_required_optional_checks(self):
        wrong=self.render(SVG.replace('210mm','208mm').replace('210 297','208 297'))
        actual=self.render(SVG,'good')
        merged=self.d/'merged.pdf'
        with fitz.open() as out,fitz.open(actual) as a,fitz.open(wrong) as b:
            out.insert_pdf(a);out.insert_pdf(b);out.save(merged)
        r=audit(self.source,merged,required_ocgs=['DIMENSIONS'],required_fonts=['Nonexistent Face'])
        self.assertEqual(set(self.codes(r)),{'PDF01','PDF02','PDF06','PDF07'})
        self.assertEqual(r['matched_label_count'],4)

if __name__=='__main__':unittest.main()
