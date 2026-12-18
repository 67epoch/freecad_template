#!/usr/bin/env python3
"""Independently measure rendered SVG dimension text and require paper-space clearance."""
import argparse
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
from itertools import combinations
import xml.etree.ElementTree as ET

NS='{http://www.w3.org/2000/svg}'
PX_PER_MM=96/25.4
FLOAT=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
ROTATE=re.compile(rf'rotate\(\s*({FLOAT})(?:[\s,]+({FLOAT})[\s,]+({FLOAT}))?\s*\)')
BASE_LAYERS={'GEOM-VISIBLE','GEOM-HIDDEN','GEOM-CENTER','GEOM-HATCH','DIMENSIONS','WELD-SYMBOLS',
             'ANN-TEXT','ANN-REQUIREMENT','VIEW-LABEL'}

def edges(poly):return zip(poly,poly[1:]+poly[:1])

def inside(p,poly):
    sides=[(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) for a,b in edges(poly)]
    return not (min(sides)<-1e-8 and max(sides)>1e-8)

def on_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; n=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/n)) if n else 0
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))

def segment_distance(a,b,c,d):
    def area(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    if area(a,b,c)*area(a,b,d)<0 and area(c,d,a)*area(c,d,b)<0:return 0.
    return min(on_segment(a,c,d),on_segment(b,c,d),on_segment(c,a,b),on_segment(d,a,b))

def line_gap(a,b,poly):
    if inside(a,poly) or inside(b,poly):return 0.
    return min(segment_distance(a,b,c,d) for c,d in edges(poly))

def poly_gap(a,b):
    return min(line_gap(p,q,b) for p,q in edges(a)) if not inside(b[0],a) else 0.

def rotate_box(bounds,xf):
    x,y,w,h=bounds; p=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
    if not xf:return p
    m=ROTATE.fullmatch(xf)
    if not m:raise ValueError(f'unsupported dimension text transform {xf}')
    ang=math.radians(float(m[1]));a,b=float(m[2] or 0),float(m[3] or 0)
    c,s=math.cos(ang),math.sin(ang)
    return [(a+(x-a)*c-(y-b)*s,b+(x-a)*s+(y-b)*c) for x,y in p]

def stroke_shapes(el):
    tag=el.tag.rsplit('}',1)[-1]
    if tag=='line':
        yield 'line',[(float(el.get('x1','0')),float(el.get('y1','0'))),
                      (float(el.get('x2','0')),float(el.get('y2','0')))]
    elif tag in ('polyline','polygon'):
        coords=list(map(float,re.findall(FLOAT,el.get('points',''))))
        if len(coords)%2:raise ValueError('bad SVG points')
        p=list(zip(coords[::2],coords[1::2]))
        if tag=='polygon' and len(p)>2:yield 'polygon',p
        else:
            for a,b in zip(p,p[1:]):yield 'line',[a,b]
    elif tag=='circle':
        x,y,r=map(float,(el.get('cx','0'),el.get('cy','0'),el.get('r','0')))
        p=[(x+r*math.cos(i*math.tau/64),y+r*math.sin(i*math.tau/64)) for i in range(64)]
        if el.get('fill','none')!='none':yield 'polygon',p
        else:
            for a,b in edges(p):yield 'line',[a,b]
    elif tag in ('path','rect','ellipse'):
        raise ValueError(f'unsupported visible vector geometry {tag}; flatten before clearance check')

def font_family_verified(n):
    p=subprocess.run(['fc-match','-f','%{family}\\n',n],text=True,check=True,capture_output=True)
    return any(n.lower().replace(' ','')==q.lower().replace(' ','') for line in p.stdout.splitlines() for q in line.split(','))

def query_ink(nodes,root,inkscape):
    width=float(root.get('width').removesuffix('mm'));height=float(root.get('height').removesuffix('mm'))
    vals=list(map(float,root.get('viewBox').split()))
    if root.get('width')!=f'{root.get("width").removesuffix("mm")}mm' or not root.get('height').endswith('mm') or vals!=[0.,0.,width,height]:
        raise ValueError('SVG must use explicit mm and a matching, zero-origin viewBox')
    fresh=ET.Element(NS+'svg',root.attrib)
    for i,node in enumerate(nodes):
        k=copy.deepcopy(node);k.set('id',f'ink_{i}');k.attrib.pop('transform',None);fresh.append(k)
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'ink.svg';ET.ElementTree(fresh).write(f,encoding='utf-8')
        proc=subprocess.run([inkscape,'--query-all',str(f)],check=True,text=True,capture_output=True,timeout=45)
    b={}
    for row in csv.reader(proc.stdout.splitlines()):
        if len(row)==5 and re.fullmatch(r'ink_\d+',row[0]):b[int(row[0][4:])]=tuple(float(x)/PX_PER_MM for x in row[1:])
    if len(b)!=len(nodes) or any(b[i][2]<=0 or b[i][3]<=0 for i in b):
        raise ValueError('Inkscape did not return usable ink bounds for every text element')
    return b

def audit(path,*,view=None,clearance=.32,inkscape='inkscape'):
    path=Path(path);root=ET.parse(path).getroot()
    labels=[]; features=[]
    for grp in root:
        layer=grp.get('id')
        if layer not in BASE_LAYERS or grp.get('display')=='none':continue
        if 'display:none' in grp.get('style',''):continue
        for e in grp:
            # Generated TechDraw drawing layers are flat. Failing closed here avoids ignoring transformed strokes.
            if e.tag==NS+'g' or (e.get('transform') and e.tag!=NS+'text'):
                raise ValueError(f'{layer}: nested/transformed geometry must be normalized')
            if e.tag==NS+'text':
                if not ''.join(e.itertext()).strip():continue
                labels.append((e,layer,layer=='DIMENSIONS' and (view is None or view==e.get('data-view'))))
            else:
                for kind,points in stroke_shapes(e):
                    features.append((kind,points,layer,e.get('data-dimension-id',''),
                                     e.get('data-role',''),float(e.get('stroke-width','.0'))/2))
    targets=sum(q[2] for q in labels)
    if not targets:raise ValueError('no target dimension labels found')
    fonts={e.get('font-family') for e,_,_ in labels}
    if not all(n and font_family_verified(n) for n in fonts):
        raise ValueError(f'missing exact installed fonts: {sorted(str(n) for n in fonts)}')
    bounds=query_ink([e for e,_,_ in labels],root,inkscape)
    shapes=[rotate_box(bounds[i],e.get('transform')) for i,(e,_,_) in enumerate(labels)]
    def caption(i):
        e,l,_=labels[i]
        return dict(text=''.join(e.itertext()).strip(),layer=l,dimension=e.get('data-dimension-id'),view=e.get('data-view'),
                    ink=[[round(x,4),round(y,4)] for x,y in shapes[i]])
    problems=[];closest=math.inf
    for i,j in combinations(range(len(labels)),2):
        if not (labels[i][2] or labels[j][2]):continue
        d=poly_gap(shapes[i],shapes[j]);closest=min(closest,d)
        if d<clearance:problems.append({'code':'VIS01','label':caption(i),'other_label':caption(j),'clearance_mm':round(d,4)})
    outs=[]
    for i,(_,l,target) in enumerate(labels):
        if not target:continue
        poly=shapes[i]
        for k,p,other,owner,role,halfstroke in features:
            d=(line_gap(*p,poly) if k=='line' else poly_gap(poly,p))-halfstroke
            closest=min(closest,d)
            if d<clearance:
                row={'code':'VIS02','label':caption(i),'layer':other,'dimension':owner,'role':role,
                     'geometry':[[round(x,4),round(y,4)] for x,y in p],'clearance_mm':round(d,4)}
                outs.append(row)
    problems.extend(outs)
    return {'passed':not problems,'svg_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'target_labels':targets,'required_clearance_mm':clearance,
            'minimum_clearance_mm':round(closest,4),'violations':problems}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('svg',type=Path)
    p.add_argument('--view');p.add_argument('--clearance',type=float,default=.32)
    p.add_argument('--out',type=Path);p.add_argument('--inkscape',default='inkscape')
    q=p.parse_args()
    try:
        if not 0<q.clearance<=2:raise ValueError('clearance out of range')
        out=audit(q.svg,view=q.view,clearance=q.clearance,inkscape=q.inkscape)
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError,ET.ParseError) as e:
        out={'passed':False,'violations':[{'code':'VIS00','detail':str(e)}]}
    s=json.dumps(out,ensure_ascii=False,indent=2)
    if q.out:q.out.write_text(s+'\n',encoding='utf-8')
    else:print(s)
    return 0 if out['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
