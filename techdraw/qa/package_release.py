#!/usr/bin/env python3
"""Single audit/release entry: make a new snapshot and run every final-sheet gate."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from uuid import uuid4
from release_gate import validate_release
from release_snapshot import Snapshot, SnapshotError, sha
from visual_clearance import audit as audit_ink
from line_readback import inspect as audit_lines

def _native(root, python):
    gate=Path(__file__).with_name('freecad_native_gate.py')
    p=subprocess.run([python,str(gate),str(root)],text=True,capture_output=True,timeout=180)
    try:
        report=json.loads(p.stdout)
    except ValueError:
        raise SnapshotError('FreeCAD native readback did not return a valid report') from None
    if p.returncode or report.get('passed') is not True:
        raise SnapshotError(f"FreeCAD native sheet check failed: {report.get('violations')}")
    return report

def _pdf(svg,pdf):
    from pdf_readback import audit, DEFAULT_LAYERS
    tags=ET.parse(svg).getroot()
    want=tuple(sorted({n.get('font-family') for g in tags if g.get('id') in DEFAULT_LAYERS
                       for n in g.iter() if n.tag.endswith('}text') and n.get('font-family')}))
    if not want:raise SnapshotError('could not establish expected embedded PDF fonts')
    return audit(svg,pdf,required_fonts=want)

def qualify(snapshot, freecad_python, *, _ink=audit_ink, _native_check=_native, _pdf_check=_pdf,
            _geometry=validate_release, _line_check=audit_lines):
    """Internal test hooks are not exposed as CLI options."""
    root=snapshot.frozen
    out={'passed':False,'run_id':str(uuid4()),'checked_at_utc':datetime.now(timezone.utc).isoformat(),
         'snapshot_id':snapshot.content_id,'artifacts_sha256':snapshot.hashes,
         'sheet_ids':snapshot.pages,'geometry':{},'line_styles':{},'svg_ink':{},'pdf_readback':{},'native_readback':{}}
    out['gate_code_sha256']={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py')) if not p.name.startswith('test_')}
    # Early failures block publication rather than copying a previous successful report.
    stage='geometry'
    try:
        validate_code=out['gate_code_sha256']
        geo=_geometry(root)
        out[stage]=geo
        expected_artifacts={name:digest for name,digest in snapshot.hashes.items() if snapshot.files[name]!='ledger'}
        if geo.get('passed') is not True or geo.get('sha256')!=expected_artifacts:
            raise SnapshotError('projection, anchors, dimensions, or evidence does not match the exact sheet set')
        for name in snapshot.pages:
            svg=root/'SVG'/f'{name}.svg'
            pdf=root/'PDF'/f'{name}.pdf'
            stage='line_styles'
            style=_line_check(svg);out[stage][name]=style
            if style.get('passed') is not True:raise SnapshotError(f'{name}: generated line type or thickness failed')
            stage='svg_ink'
            v=_ink(svg);out[stage][name]=v
            if v.get('passed') is not True or v.get('svg_sha256')!=snapshot.hashes[f'SVG/{name}.svg']:
                raise SnapshotError(f'{name}: rendered text clearance failed or SVG hash differs')
            stage='pdf_readback'
            # Both input digests are verified again after the renderer-specific readback.
            d=_pdf_check(svg,pdf);out[stage][name]=d
            if d.get('passed') is not True or sha(pdf)!=snapshot.hashes[f'PDF/{name}.pdf'] or sha(svg)!=snapshot.hashes[f'SVG/{name}.svg']:
                raise SnapshotError(f'{name}: final PDF does not match its expected page, labels or positions')
        stage='native_readback'
        n=_native_check(root,freecad_python);out[stage]=n.get('pages',{})
        if n.get('passed') is not True or set(out[stage])!=set(snapshot.pages):
            raise SnapshotError('missing fresh native results for one or more sheets')
        for name in snapshot.pages:
            v=out[stage][name]
            if v.get('passed') is not True or v.get('embedded_svg_sha256')!=snapshot.hashes[f'SVG/{name}.svg']:
                raise SnapshotError(f'{name}: FCStd embedded sheet is stale or missing')
        stage='final_binding'
        snapshot.verify_frozen();snapshot.verify_input()
        if any(sha(Path(__file__).parent/name)!=h for name,h in validate_code.items()):
            raise SnapshotError('gate rules changed during validation; start a new check')
    except (ValueError,TypeError,KeyError,OSError,ImportError,ET.ParseError,subprocess.SubprocessError) as e:
        out['failed_at']=stage;out['reason']=str(e)
    else:
        out['passed']=True
    return out

def run(source,*,freecad_python,archive=None,generation=None,expected_sheets=None):
    with tempfile.TemporaryDirectory(prefix='drawing-qa-') as t:
        s=Snapshot(source,Path(t)/'frozen')
        if expected_sheets is not None and (len(expected_sheets)!=len(set(expected_sheets)) or set(expected_sheets)!=set(s.pages)):
            raise SnapshotError('generated sheet IDs do not match the explicitly requested drawing set')
        proof=qualify(s,freecad_python)
        if generation is not None:proof['generation']=generation
        if archive is not None and proof['passed']:
            s.archive(archive,proof)
            proof['archive']=str(Path(archive).resolve())
        return proof

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('archive',nargs='?',type=Path,
                   help='new ZIP; omit for verification-only (no archive)')
    p.add_argument('--freecad-python',required=True,help='Python executable with FreeCAD and Part available')
    p.add_argument('--report',type=Path,help='optional new JSON diagnostic output, never read as input')
    p.add_argument('--expect-sheet',action='append',help='optional external target sheet ID, repeat for a set')
    q=p.parse_args()
    if q.report and (q.report.exists() or q.report.resolve().is_relative_to(q.source.resolve())):
        p.error('report must be a new file outside the drawing staging set')
    try:proof=run(q.source,freecad_python=q.freecad_python,archive=q.archive,expected_sheets=q.expect_sheet)
    except (TypeError,ValueError,KeyError,OSError) as e:proof={'passed':False,'failed_at':'snapshot_or_publish','reason':str(e)}
    s=json.dumps(proof,ensure_ascii=False,indent=2)+'\n'
    if q.report:
        with q.report.open('x',encoding='utf-8') as f:f.write(s)
    else:print(s,end='')
    return 0 if proof['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
