#!/usr/bin/env python3
"""Open native FreeCAD evidence to independently verify the feature-count ledger.

Run in a FreeCAD Python runtime (FreeCAD and Part must be importable).
"""
import argparse
import json
import hashlib
import math
from pathlib import Path
import re
import sys
from zipfile import ZipFile
def embedded_svg_digest(native,svg_name):
    with ZipFile(native) as doc:
        hits=[v for v in doc.namelist() if Path(v).name==svg_name]
        if len(hits)!=1:raise ValueError(f'expected one embedded final sheet: {svg_name}')
        return hashlib.sha256(doc.read(hits[0])).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    q=p.parse_args()
    try:
        import FreeCAD as App
        import Part
        data=json.loads((q.release/'checks_v1.json').read_text(encoding='utf-8'))
        if data.get('checks_version')!='1.0.0' or not data.get('pages'):raise ValueError('missing checks v1 pages')
    except Exception as e:
        print(json.dumps({'passed':False,'violations':[str(e)]},ensure_ascii=False));return 1
    errors=[];count=0;natives=0;pages={}
    for page in data['pages']:
        name=page['drawing'];code=page['code']
        if name!=Path(name).name:return 1
        start=len(errors);doc=None
        native_file=(q.release/'FCStd'/f'{name}.FCStd').resolve()
        svg_name=f'{name}.svg'
        svg_hash=None
        try:
            svg_hash=embedded_svg_digest(native_file,svg_name)
            doc=App.openDocument(str(native_file))
            exact=hashlib.sha256((q.release/'SVG'/svg_name).read_bytes()).hexdigest()
            drawing=doc.getObject('Drawing')
            template=drawing.Template if drawing else None
            if svg_hash!=exact or template is None or Path(str(template.Template)).name!=svg_name:
                errors.append(f'{code}: native Drawing page is not linked to the exact verified SVG')
            candidates=[]
            for o in doc.Objects:
                sh=getattr(o,'Shape',None)
                if sh and not sh.isNull() and sh.Solids and sh.isValid():candidates.append((o,sh))
            if len(candidates)!=1:
                errors.append(f'{code}: expected one valid native drawn body, got {len(candidates)}')
                continue
            _,sh=candidates[0];natives+=1
            pts=[]
            for f in page['repeated_features']:
                for member in f['members']:
                    m=re.fullmatch(r'Face([1-9][0-9]*)',member['id'])
                    if not m or int(m.group(1))>len(sh.Faces):errors.append(f'{code}: invalid native face {member["id"]}');continue
                    face=sh.Faces[int(m.group(1))-1]
                    cm=face.CenterOfMass
                    if math.dist((cm.x,cm.y,cm.z),member['center_mm'])>.02:
                        errors.append(f'{code}: native geometry not at declared position {member["id"]}')
                    kind=type(face.Surface).__name__
                    if kind!=member['surface']:errors.append(f'{code}: actual {member["id"]} is {kind}, expected {member["surface"]}')
                    if f['kind']=='R' and hasattr(face.Surface,'Radius') and abs(face.Surface.Radius-float(f['value_mm']))>.02:
                        errors.append(f'{code}: {member["id"]} actual R{face.Surface.Radius:g} differs from R{f["value_mm"]}')
                    count+=1
            if len(doc.findObjects('TechDraw::DrawPage'))<2:errors.append(f'{code}: expected original and audit drawing pages')
        except Exception as e:errors.append(f'{code}: {e}')
        finally:
            if doc is not None:
                App.closeDocument(doc.Name)
            pages[name]=dict(passed=len(errors)==start,embedded_svg_sha256=svg_hash)
    print(json.dumps({'passed':not errors,'solid_drawings':natives,'physical_feature_faces_checked':count,'violations':errors,'pages':pages},ensure_ascii=False,indent=2))
    return int(bool(errors))
if __name__=='__main__':raise SystemExit(main())
