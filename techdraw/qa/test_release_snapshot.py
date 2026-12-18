import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from package_release import qualify, run
from release_snapshot import Snapshot, SnapshotError

def source(root,pages=('A','B')):
    for d,ext in [('SVG','svg'),('PDF','pdf'),('FCStd','FCStd')]:
        (root/d).mkdir(parents=True)
        for n in pages:(root/d/f'{n}.{ext}').write_text(n+' '+ext,encoding='utf-8')
    (root/'源码').mkdir()
    (root/'checks_v1.json').write_text(json.dumps({'pages':[{'drawing':n} for n in pages]}))
    (root/'dimension_audit.json').write_text('{}')
    (root/'源码/requirements_by_drawing.json').write_text('{}')

class Proof(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup)
        self.d=Path(td.name);self.s=self.d/'source';source(self.s)
        self.snap=Snapshot(self.s,self.d/'frozen');self.calls=[]
    def fake(self,snap=None,bad=None,skip_native=None):
        snap=snap or self.snap;calls=self.calls
        def geo(root):
            calls.append(('geometry',tuple(snap.pages)))
            return {'passed':True,'sha256':{x:h for x,h in snap.hashes.items() if snap.files[x]!='ledger'}}
        def ink(path):
            calls.append(('ink',path.stem))
            return {'passed':('OVER_LINE' not in path.read_text()),'svg_sha256':snap.hashes['SVG/'+path.name]}
        def pdf(p,q):
            calls.append(('pdf',p.stem))
            return {'passed':p.stem!=bad}
        def native(root,python):
            calls.append(('native',tuple(snap.pages)))
            return {'passed':True,'pages':{x:{'passed':True,'embedded_svg_sha256':snap.hashes['SVG/'+x+'.svg']} for x in snap.pages if x!=skip_native}}
        return qualify(snap,'unused',_ink=ink,_pdf_check=pdf,_native_check=native,_geometry=geo,_line_check=lambda p: {"passed":True})
    def test_every_sheet_and_every_fresh_invocation(self):
        a=self.fake();b=self.fake()
        self.assertTrue(a['passed'] and b['passed'])
        self.assertEqual(a['snapshot_id'],b['snapshot_id'])
        self.assertNotEqual(a['run_id'],b['run_id'])
        for k in ['ink','pdf']:
            for x in ['A','B']:self.assertEqual(self.calls.count((k,x)),2)
    def test_edit_cannot_reuse_pass_or_skip_from_old_plan(self):
        a=self.fake()
        (self.s/'SVG/B.svg').write_text('OVER_LINE')
        b_snap=Snapshot(self.s,self.d/'next')
        b=self.fake(b_snap)
        self.assertFalse(b['passed'])
        self.assertEqual(b['failed_at'],'svg_ink')
        self.assertNotEqual(a['snapshot_id'],b['snapshot_id'])
        with self.assertRaises(SnapshotError):b_snap.archive(self.d/'would.zip',a)
        self.assertFalse((self.d/'would.zip').exists())
    def test_edit_after_test_before_archive_fails(self):
        a=self.fake()
        (self.s/'PDF/A.pdf').write_text('changed after check')
        with self.assertRaisesRegex(SnapshotError,'input was edited'):self.snap.archive(self.d/'would.zip',a)
    def test_missing_native_page_cannot_pass(self):
        r=self.fake(skip_native='B')
        self.assertFalse(r['passed'])
        self.assertEqual(r['failed_at'],'native_readback')
    def test_bad_pdf_with_good_svg_cannot_pass(self):
        r=self.fake(bad='B')
        self.assertFalse(r['passed'])
        self.assertEqual(r['failed_at'],'pdf_readback')
    def test_reports_and_unchecked_previews_do_not_slip_into_archive(self):
        (self.s/'出图门禁.json').write_text('external old proof must not be read')
        (self.s/'preview.pdf').write_text('unchecked, not a deliverable')
        a=self.fake()
        self.snap.archive(self.d/'final.zip',a)
        with ZipFile(self.d/'final.zip') as z:
            out=json.loads(z.read('出图门禁.json'))
            self.assertEqual(out['run_id'],a['run_id'])
            self.assertEqual(set(z.namelist()),set(self.snap.hashes)|{'出图门禁.json'})
    def test_extra_sheet_missing_sheet_or_step_refused(self):
        (self.s/'PDF/C.pdf').write_text('wrong drawing')
        with self.assertRaisesRegex(SnapshotError,'set mismatch'):Snapshot(self.s,self.d/'other')
        (self.s/'PDF/C.pdf').unlink()
        (self.s/'FCStd/A.FCStd').unlink()
        with self.assertRaisesRegex(SnapshotError,'set mismatch'):Snapshot(self.s,self.d/'other')
    def test_fresh_adapter_may_not_silently_drop_a_requested_sheet(self):
        with self.assertRaisesRegex(SnapshotError,'explicitly requested'):
            run(self.s,freecad_python='test only',expected_sheets=['A','B','C'])
    def test_sheet_symlink_rejected(self):
        p=self.s/'SVG/B.svg';p.unlink();p.symlink_to(self.s/'SVG/A.svg')
        with self.assertRaisesRegex(SnapshotError,'symlink'):Snapshot(self.s,self.d/'other')
