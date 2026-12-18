#!/usr/bin/env python3
"""Release gate for TechDraw projection/annotation evidence in page mm."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from itertools import combinations
from slot_checks import setup, outline_probes, axis_covers, dimension_status, quantity_ok

EPS = .05
AXIS_OVERHANG = .5
NUMBER = r'(?:\d+(?:\.\d+)?|\.\d+)'
FEATURE = re.compile(rf'(?:(\d+)\s*[×xX]\s*)?([RC])\s*({NUMBER})', re.ASCII)

def finite(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"not a finite number: {v!r}")
    return float(v)

def point(p):
    if not isinstance(p, (tuple, list)) or len(p) != 2:
        raise ValueError(f"not an XY point: {p!r}")
    return tuple(finite(v) for v in p)

def segment(s):
    a, b = tuple(map(point, s))
    if math.dist(a, b) <= 1e-8:
        raise ValueError(f"degenerate segment: {s!r}")
    return a, b

def within(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1., max(0., ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx*dx+dy*dy)))
    return math.dist(p, (a[0]+t*dx, a[1]+t*dy))

def cross(a, b, c, d):
    """Detect a proper transverse crossing, excluding common endpoints."""
    def dist_line(p, q, v):
        return ((q[0]-p[0])*(v[1]-p[1])-(q[1]-p[1])*(v[0]-p[0]))/math.dist(p,q)
    j, k = dist_line(a,b,c), dist_line(a,b,d)
    l, m = dist_line(c,d,a), dist_line(c,d,b)
    return min(j,k)<-EPS and max(j,k)>EPS and min(l,m)<-EPS and max(l,m)>EPS

def covers_axis(line, axis, at, span):
    idx = 1 if axis == 'H' else 0
    a, b = line
    if max(abs(a[idx]-at),abs(b[idx]-at)) > EPS:
        return False
    lo, hi = sorted((a[1-idx],b[1-idx]))
    return lo <= span[0]+EPS and hi >= span[1]-EPS

def axis_rows(points, axis):
    """Infer aligned multi-hole rows from unique model-derived aperture centers."""
    ix = 1 if axis == 'H' else 0
    groups = []
    for p in sorted(set(points),key=lambda p:(p[ix],p[1-ix])):
        if not groups or p[ix]-groups[-1][0][ix] > EPS:
            groups.append([p])
        else:
            groups[-1].append(p)
    for g in groups:
        if len(g)>1 and max(p[1-ix] for p in g)-min(p[1-ix] for p in g)>EPS:
            at = (g[0][ix]+g[-1][ix])/2
            pos = [p[1-ix] for p in g]
            yield at,(min(pos)-AXIS_OVERHANG,max(pos)+AXIS_OVERHANG)

def validate(data, artifact_root=None):
    violations=[]
    def check(ok, code, location, detail):
        if not ok:
            violations.append(dict(code=code, location=location, detail=detail))
    if data.get('schema')!='techdraw-audit/v1':
        raise ValueError('expected techdraw-audit/v1')
    sheets=data['sheets']
    if not sheets: raise ValueError('empty sheets')
    seen=set()
    for sh in sheets:
        sid=sh['id']
        check(sid not in seen,'QA001',sid,'duplicate sheet ID')
        seen.add(sid)
        if artifact_root is not None:
            for name in ('svg','pdf','fcstd'):
                a=sh.get('artifacts',{}).get(name)
                if not a:
                    check(False,'QA002',sid,f'missing output binding: {name}')
                    continue
                root=Path(artifact_root).resolve()
                target=(root/a['path']).resolve()
                okay=target.is_relative_to(root) and target.is_file()
                if okay:
                    with target.open('rb') as f: okay=hashlib.file_digest(f,'sha256').hexdigest()==a['sha256']
                check(okay,'QA002',sid,f'artifact changed or missing: {name}')
        views=sh['views']
        if not views: raise ValueError(f'{sid}: no views')
        drawn_dims=[]
        declared_features={}
        placements={}
        vi=set()
        for v in views:
            vid=v['id']; where=sid+'/'+vid
            check(vid not in vi,'QA001',where,'duplicate view ID')
            vi.add(vid)
            outline=tuple(segment(s) for s in v['outline'])
            check(bool(outline),'QA003',where,'missing model outline evidence')
            centers=[segment(x['segment']) for x in v['centerlines']]
            for c in v['centerlines']:
                check(c.get('layer')=='GEOM-CENTER' and c.get('style')=='CENTER',
                      'QA030',where,'centerline must be on the centerline layer and be dash-dot')
            holes=[point(h['xy']) for h in v['holes']]
            slots=v['slots']
            check(bool(slots) or bool(v.get('slots_exclusion_reason')),'QA070',where,'slot review missing')
            slot_ids=set()
            groups={}
            for slot in slots:
                sid_slot=slot['id']
                check(sid_slot not in slot_ids,'QA071',where,f'duplicate slot ID {sid_slot}')
                slot_ids.add(sid_slot)
                a,b,r,w,m,u,v_axis=setup(slot)
                check(bool(outline) and all(min(within(q,*edge) for edge in outline)<=.14 for q in outline_probes(slot)),
                      'QA072',where,f'{sid_slot}: projected edges do not form a straight obround')
                for role,d,ctr,ext,code in [('slot-major',u,m,w/2+r+AXIS_OVERHANG,'QA073'),
                                           ('slot-cap-a',v_axis,a,r+AXIS_OVERHANG,'QA074'),
                                           ('slot-cap-b',v_axis,b,r+AXIS_OVERHANG,'QA076')]:
                    available=[segment(c['segment']) for c in v['centerlines'] if role in c.get('roles',[])]
                    check(any(axis_covers(line,ctr,d,ext) for line in available),code,where,f'{sid_slot}: missing/incorrect {role}')
                check(not any(min(math.dist(q,a),math.dist(q,b))<=EPS for q in holes),'QA075',where,
                      f'{sid_slot}: slot arc ends must not be counted as holes')
                holes.append(m)
                groups.setdefault(slot['dimension_group'],[]).append(slot)
            for group,items in groups.items():
                local_dims=[d for d in v['dimensions'] if d.get('slot_group')==group]
                check(quantity_ok([d.get('label','') for d in local_dims if d.get('slot_role')=='quantity'],len(items)),
                      'QA079',where,f'{group}: shared identical-slot dimension group must be marked {len(items)}处')
                for slot in items:
                    for role,good in dimension_status(slot,len(items)).items():
                        check(good,'QA077',where,f'{group}: wrong {role} for model-derived slot')
                        check([d.get('label') for d in local_dims if d.get('slot_role')==role]==[slot[role+'_label']],
                              'QA078',where,f'{group}: expected one source-style {role} label')
            for ax in ('H','V'):
                for at,span in axis_rows(holes,ax):
                    check(any(covers_axis(c,ax,at,span) for c in centers),'QA031',where,
                          f'aligned holes: missing continuous {ax} centerline at {at:.3f} mm spanning {span}')
            sx=v['symmetry']
            if not sx:
                check(bool(v.get('symmetry_exclusion_reason')),'QA040',where,'symmetry review missing; supply axes or a drawing-specific reason')
            for s in sx:
                axis=s['axis']; at=finite(s['at_mm'])
                if axis not in ('H','V'): raise ValueError('symmetry axis must be H or V')
                iy=1 if axis=='H' else 0
                v0,v1=sorted(finite(j) for j in s['extent_mm'])
                if v1-v0<=EPS: raise ValueError('invalid symmetry extent')
                check(any(covers_axis(c,axis,at,(v0-AXIS_OVERHANG,v1+AXIS_OVERHANG)) for c in centers),
                      'QA041',where,f'missing or short {axis} symmetry axis at {at:.3f} mm')
                # Any assertion of symmetry must agree with model-derived extrema.
                oc=[q[iy] for line in outline for q in line]
                if oc:check(abs(.5*(min(oc)+max(oc))-at)<=EPS,'QA042',where,'axis does not bisect the projected outline')
                def mirror(pt):
                    q=list(pt);q[iy]=2*at-q[iy];return q
                if outline:
                    probes=[q for ln in outline for q in (ln[0],ln[1],tuple((a+b)/2 for a,b in zip(*ln)))]
                    check(all(min(within(mirror(q),*ln) for ln in outline)<=.15 for q in probes),
                          'QA043',where,'specified axis does not mirror the projected outline')
                check(all(any(math.dist(mirror(q),z)<=EPS for z in holes) for q in holes),
                      'QA044',where,'specified axis does not mirror the holes')
            for d in v['dimensions']:
                did=d['id']; annot=where+'/'+did
                check(annot not in placements,'QA001',annot,'duplicate annotation id')
                placements[annot]=d
                for s in d['segments']:
                    drawn_dims.append((annot,*segment(s)))
                correct_targets = outline+tuple(centers)
                check(bool(d['anchors']),'QA010',annot,'no recorded witness or arrow anchor')
                for p in map(point,d['anchors']):
                    check(any(within(p,*s)<=EPS for s in correct_targets),'QA011',annot,
                          f'floating anchor at {p}; expected a projected outline or centerline')
                if any(abs(int(n))==0 for n in re.findall(r'^\s*(\d+)\s*[×xX]\s*[RC]',d.get('label',''))):
                    check(False,'QA052',annot,'zero-count geometry label')
            for f in v['features']:
                physical=f['physical_id']; group=f['group']; kind=f['kind']; value=finite(f['value_mm'])
                if kind not in ('R','C') or value<=0 or not group or not physical:
                    raise ValueError(f'{where}: invalid feature evidence')
                if group not in declared_features:
                    declared_features[group]={}
                sig=declared_features[group].get(physical)
                check(sig is None or sig==(kind,value),'QA050',where,f'physical feature definition conflicts: {physical}')
                declared_features[group][physical]=(kind,value)
        explicit_groups={}
        for annot,d in placements.items():
            if d.get('feature_group'):
                explicit_groups.setdefault(d['feature_group'],[]).append((annot,d))
            elif FEATURE.fullmatch(d.get('label','').strip()):
                check(False,'QA055',annot,'R/C callout lacks physical feature-group evidence')
        owner={}
        for group, members in declared_features.items():
            for physical in members:
                if physical in owner and owner[physical]!=group:
                    check(False,'QA056',sid,f'physical feature counted twice: {physical}')
                owner[physical]=group
            values=set(members.values()); found=explicit_groups.get(group,[])
            check(len(values)==1,'QA051',sid,f'mixed R/C or sizes in group: {group}')
            check(len(found)==1,'QA052',sid,f'expected one R/C callout for {group}, found {len(found)}')
            if len(values)==1 and len(found)==1:
                (kind,value),=values
                annot,d=found[0]
                m=FEATURE.fullmatch(d.get('label','').strip())
                count=len(members)
                ok=bool(m) and int(m.group(1) or 1)==count and m.group(2)==kind and abs(float(m.group(3))-value)<.0005
                check(ok,'QA053',annot,f'actual group has {count}×{kind}{value:g}; label is {d.get("label")!r}')
        for group in set(explicit_groups)-set(declared_features):
            check(False,'QA054',sid,f'annotation group not present on model: {group}')
        for (d,a,b),(e,c,g) in combinations(drawn_dims,2):
            if d!=e:check(not cross(a,b,c,g),'QA021',sid,f'dimension paths cross: {d} and {e}')
        # Outline intersections are not blanket failures: extension lines may pass through model outlines.
        if not drawn_dims:
            check(False,'QA004',sid,'no dimension segments exported')
    return violations

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('--artifacts',type=Path,help='Check binding to rendered SVG/PDF/FCStd files.')
    q=p.parse_args()
    try:
        with q.manifest.open(encoding='utf-8') as f:r=validate(json.load(f),q.artifacts)
    except (ValueError,TypeError,KeyError, OSError) as e:
        r=[{'code':'QA000','location':str(q.manifest),'detail':str(e)}]
    print(json.dumps({'passed':not r,'violations':r},ensure_ascii=False,indent=2))
    return 0 if not r else 1

if __name__=='__main__':
    raise SystemExit(main())
