"""Smoke-test the public checkout; fixture contains no project data."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RENDER=Path(__file__).resolve().parents[1]/'requirements'/'render_note.py'

class RequirementRendererSmoke(unittest.TestCase):
    def render(self,status):
        ret=None
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'fixture.json';out=Path(d)/'test.svg'
            sample = {'groups': [{'group_id':'EXAMPLE', 'draw_no':'TEST', 'name':'fixture', 'type':'mock', 'status':status,
                                  'references':[], 'clauses':[{'order':1, 'text':'仅用于自动测试。'}]}]}
            f.write_text(json.dumps(sample, ensure_ascii=False), encoding='utf-8')
            ret=subprocess.run([sys.executable,str(RENDER),'--library',str(f),'--drawing','TEST','--accept-source','--out',str(out)],
                               capture_output=True,text=True)
            return ret,out.read_text() if out.exists() else None
    def test_verified_clause_can_render(self):
        ret,raw=self.render('visual_verified')
        self.assertEqual(ret.returncode,0,ret.stderr)
        self.assertIn('仅用于自动测试。',raw)
    def test_ocr_candidate_cannot_render(self):
        ret,raw=self.render('ocr_candidate')
        self.assertNotEqual(ret.returncode,0)
        self.assertIsNone(raw)

if __name__=='__main__':unittest.main()
