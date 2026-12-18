"""Check generated line semantics separately from annotation density."""
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

NS='{http://www.w3.org/2000/svg}'
LAYERS={'GEOM-VISIBLE':'continuous','GEOM-HIDDEN':'hidden','GEOM-CENTER':'center','DIMENSIONS':'continuous'}
F=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'

def as_dashes(raw):
    if not raw or raw=='none':return []
    parts=re.split(r'\s*,\s*|\s+',raw.strip())
    if not parts or not all(re.fullmatch(F,p) for p in parts):raise ValueError('invalid line dash format')
    vals=list(map(float,parts))
    if not all(math.isfinite(x) and x>0 for x in vals):raise ValueError('invalid dash length')
    return vals

def inspect(svg):
    doc=ET.parse(Path(svg)).getroot()
    out=[]; measured={}
    for layer in doc:
        id=layer.get('id')
        if id not in LAYERS:continue
        expected=LAYERS[id]
        for i,n in enumerate(layer):
            if n.tag not in {NS+'line',NS+'polyline',NS+'path'}:continue
            key=n.get('data-dimension-id') or str(i+1)
            try:
                dashes=as_dashes(n.get('stroke-dasharray') or layer.get('stroke-dasharray'))
                stroke=float(n.get('stroke-width') or layer.get('stroke-width') or 'nan')
                if not math.isfinite(stroke) or stroke<=0:raise ValueError('missing positive line width')
            except ValueError as e:
                out.append(dict(code='LINE01',layer=id,item=key,detail=str(e)));continue
            measured.setdefault(id,[]).append(stroke)
            good=(not dashes if expected=='continuous' else
                  (len(dashes)==2 and dashes[0]>dashes[1]) if expected=='hidden' else
                  (len(dashes)==4 and dashes[0]>max(dashes[1:])))
            if not good:
                out.append(dict(code='LINE02',layer=id,item=key,detail=f'expected {expected}, got {dashes}'))
    visible=measured.get('GEOM-VISIBLE',[])
    dims=measured.get('DIMENSIONS',[])
    if not visible or not dims:
        out.append(dict(code='LINE03',detail='no visible contours or no expected dimension line evidence'))
    else:
        thin=[w for k,values in measured.items() if k!='GEOM-VISIBLE' for w in values]
        if thin and max(thin)>=min(visible):
            out.append(dict(code='LINE04',detail='dimension, hidden or center lines not thinner than the visible outline'))
    return dict(passed=not out,violations=out,counts={k:len(v) for k,v in measured.items()})
