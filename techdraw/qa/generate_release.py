#!/usr/bin/env python3
"""Run a trusted local FreeCAD adapter in a fresh workspace, then always test the output."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from package_release import run
from release_snapshot import SnapshotError, sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--adapter',type=Path,required=True,
                   help='trusted local Python adapter; receives one fresh output-directory argument')
    p.add_argument('--adapter-python',required=True)
    p.add_argument('--freecad-python',required=True)
    p.add_argument('--archive',type=Path,help='new ZIP; omit for audit-only')
    p.add_argument('--expect-sheet',action='append',required=True,help='requested sheet ID; repeat for a batch')
    p.add_argument('--report',type=Path,help='new external result path; not accepted as input')
    q=p.parse_args()
    if q.report and q.report.exists():p.error('report must not exist')
    if q.archive and q.archive.exists():p.error('archive must not exist')
    proof={}
    try:
        script=q.adapter.resolve(strict=True)
        if not script.is_file():raise SnapshotError('adapter not a file')
        adapter_hash=sha(script)
        with tempfile.TemporaryDirectory(prefix='techdraw-render-') as td:
            work=Path(td)/'stage';work.mkdir()
            # Never run a user-supplied command through a shell. The selected local
            # adapter is trusted application code, not a recipe found in a drawing.
            result=subprocess.run([q.adapter_python,str(script),str(work)],capture_output=True,text=True,timeout=600)
            if result.returncode:raise SnapshotError('generation failed: '+result.stderr[-2400:])
            if sha(script)!=adapter_hash:raise SnapshotError('adapter changed during generation')
            proof=run(work,freecad_python=q.freecad_python,archive=q.archive,
                      generation={'adapter_sha256':adapter_hash,'fresh_staging':True},expected_sheets=q.expect_sheet)
    except (ValueError,TypeError,OSError,subprocess.SubprocessError) as e:
        proof={'passed':False,'failed_at':'generate_or_snapshot','reason':str(e)}
    payload=json.dumps(proof,ensure_ascii=False,indent=2)+'\n'
    if q.report:
        with q.report.open('x',encoding='utf-8') as f:f.write(payload)
    else:print(payload,end='')
    return 0 if proof.get('passed') else 1

if __name__=='__main__':raise SystemExit(main())
