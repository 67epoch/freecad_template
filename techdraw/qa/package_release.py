#!/usr/bin/env python3
"""Fail-closed release entry point for a generated TechDraw drawing set."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
from release_gate import validate_release, digest
from visual_clearance import audit as audit_ink

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('archive',type=Path)
    p.add_argument('--freecad-python',required=True,help='Python executable with FreeCAD and Part available.')
    q=p.parse_args()
    root=q.source.resolve();dest=q.archive.resolve()
    if dest.is_relative_to(root) or dest.exists():
        p.error('Use a new output ZIP outside the release directory.')
    verify=validate_release(root)
    if not verify['passed']:
        print(json.dumps(verify,ensure_ascii=False,indent=2));return 1
    visual={}
    for svg in sorted((root/'SVG').glob('*.svg')):
        try:
            page=audit_ink(svg)
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            print(json.dumps({'passed':False,'check':'annotation clearance','svg':svg.name,'detail':str(e)},ensure_ascii=False))
            return 1
        if not page['passed'] or page['svg_sha256']!=verify['sha256'].get(str(svg.relative_to(root))):
            print(json.dumps({'passed':False,'check':'annotation clearance','svg':svg.name,**page},ensure_ascii=False))
            return 1
        visual[svg.stem]=page
    verify['visual_clearance']=visual
    native=subprocess.run([q.freecad_python,str(Path(__file__).with_name('freecad_native_gate.py')),str(root)],
                           text=True,capture_output=True,check=False)
    if native.returncode:
        print(native.stdout);print(native.stderr);return 1
    try:
        proof=json.loads(native.stdout)
        if not proof['passed']:return 1
    except (ValueError,KeyError):
        print('Native proof unreadable; no package written.');return 1
    verify['native']=proof
    trial=None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent,prefix=dest.stem,suffix='.tmp',delete=False) as f:
            trial=Path(f.name)
        with ZipFile(trial,'w',ZIP_DEFLATED) as z:
            for f in sorted(root.rglob('*')):
                if not f.is_file() or f.is_symlink():continue
                rel=f.relative_to(root);fn=str(rel)
                if any(a.startswith('.') or a=='__pycache__' for a in rel.parts):continue
                if f.suffix.lower() not in {'.fcstd','.svg','.pdf','.png','.py','.md','.csv','.json','.txt'}:continue
                if f.name=='出图门禁.json' or '图层缓存' in fn:continue
                if fn in verify['sha256'] and digest(f)!=verify['sha256'][fn]:
                    raise RuntimeError(f'artifact changed during release: {fn}')
                z.write(f,fn)
            z.writestr('出图门禁.json',json.dumps(verify,ensure_ascii=False,indent=2)+'\n')
            # Include the tested gate in each package so it can be rerun independently.
            qa_dir=Path(__file__).resolve().parent
            for f in sorted(qa_dir.glob('*.py')):z.write(f,'门禁源码/techdraw/qa/'+f.name)
            for rel in ('qa/README.md','requirements/render_note.py','requirements/README.md'):
                supporting=qa_dir.parent/rel
                if supporting.is_file():z.write(supporting,'门禁源码/techdraw/'+rel)
        # Link rather than replace, preserving a concurrently created destination.
        os.link(trial,dest)
    finally:
        if trial is not None:trial.unlink(missing_ok=True)
    print(json.dumps({'archive':str(dest),'svg_passed':True,'native':proof,'pages':verify['pages']},ensure_ascii=False))
    return 0
if __name__=='__main__':raise SystemExit(main())
