#!/usr/bin/env python3
"""Open native FreeCAD evidence to independently verify the feature-count ledger.

Run in a FreeCAD Python runtime (FreeCAD and Part must be importable).
"""
import argparse
import json
import math
from pathlib import Path
import re
import sys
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
    errors=[];count=0;natives=0
    for page in data['pages']:
        name=page['drawing'];code=page['code']
        if name!=Path(name).name:return 1
        try:
            doc=App.openDocument(str((q.release/'FCStd'/f'{name}.FCStd').resolve()))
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
            if 'doc' in locals() and doc is not None:
                App.closeDocument(doc.Name);doc=None
    print(json.dumps({'passed':not errors,'solid_drawings':natives,'physical_feature_faces_checked':count,'violations':errors},ensure_ascii=False,indent=2))
    return int(bool(errors))
if __name__=='__main__':raise SystemExit(main())
