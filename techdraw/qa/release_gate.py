#!/usr/bin/env python3
"""Independently check serialized layered SVG and the CAD projection audit ledger."""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from drawing_gate import (AXIS_OVERHANG, EPS, FEATURE, covers_axis, cross, finite, point, segment, within)

from slot_checks import setup, axes_status, axis_covers, outline_probes, dimension_status, measurement_anchors_ok, quantity_ok
from gb_slot_profile import EndSlot, check_group

SVG='{http://www.w3.org/2000/svg}'
ROLES={'horizontal':'H','vertical':'V'}
PAPER_KEYS=('hole_rows','symmetry_axes','repeated_features','slots')
FLOAT=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def geometry(n):
    if n.tag==SVG+'line':
        return segment([[float(n.get('x1','0')),float(n.get('y1','0'))],
                        [float(n.get('x2','0')),float(n.get('y2','0'))]])
    return None

def equal_span(a,b):
    return min(max(math.dist(a[0],b[0]),math.dist(a[1],b[1])),
               max(math.dist(a[0],b[1]),math.dist(a[1],b[0])))<=EPS

def to_outline(layer):
    out=[]
    for e in layer.iter():
        if e.tag==SVG+'line':
            out.append(geometry(e))
        elif e.tag in (SVG+'polyline',SVG+'polygon'):
            xy=list(map(float,re.findall(FLOAT,e.get('points',''))))
            if len(xy)%2:raise ValueError('malformed SVG polyline points')
            pts=list(zip(xy[::2],xy[1::2]))
            if pts and e.tag==SVG+'polygon':pts.append(pts[0])
            out.extend((a,b) for a,b in zip(pts,pts[1:]) if math.dist(a,b)>1e-8)
    return out

def axis_role(rows,view,role,wanted):
    return any(v==view and role in roles and equal_span(wanted,s) for s,v,roles in rows)

def dist_paper(slot):
    return math.dist(*map(point,slot['end_centers']))

def label_key(s):
    return re.sub(r'\s+','',s).replace('x','×').replace('X','×')

def validate_release(root):
    root=Path(root)
    record=json.loads((root/'checks_v1.json').read_text(encoding='utf-8'))
    if record.get('checks_version')!='1.0.0':raise ValueError('unsupported checks_v1 version')
    base=json.loads((root/'dimension_audit.json').read_text(encoding='utf-8'))
    notes=json.loads((root/'源码/requirements_by_drawing.json').read_text(encoding='utf-8'))
    fail=[];summary={};files={}
    def check(ok,code,page,reason):
        if not ok:fail.append(dict(code=code,page=page,reason=reason))
    pages=record['pages']; codes=[p['code'] for p in pages]
    check(bool(pages) and len(codes)==len(set(codes)) and set(codes)==set(base),'R001','*','missing or duplicate evidence pages')
    expected={p['drawing'] for p in pages}
    for directory,ext in [('SVG','.svg'),('FCStd','.FCStd'),('PDF','.pdf')]:
        check({x.stem for x in (root/directory).glob('*'+ext)}==expected,'R002','*',f'{directory}: sheet set does not match ledger')
    for p in pages:
        code=p['code'];n=p['drawing'];stat=base[code]
        check(n==Path(n).name and p.get('paper_units')=='mm' and p.get('origin')=='upper-left','R003',code,'invalid coordinate or sheet name')
        svg=root/'SVG'/f'{n}.svg';pdf=root/'PDF'/f'{n}.pdf';fc=root/'FCStd'/f'{n}.FCStd'
        if not all(x.is_file() for x in (svg,pdf,fc)):continue
        for path in (svg,pdf,fc):files[str(path.relative_to(root))]=digest(path)
        doc=ET.parse(svg).getroot()
        layers={x.get('id'):x for x in doc if x.tag==SVG+'g'}
        dim=layers['DIMENSIONS'];centers=[]
        for l in layers.get('GEOM-CENTER',[]):
            if l.tag!=SVG+'line':continue
            vals=[float(x) for x in re.findall(FLOAT,l.get('stroke-dasharray',''))]
            check(len(vals)==4 and vals[0]>max(vals[1:]) and finite(float(l.get('stroke-width','1')))<=.20,
                  'R030',code,'centerline is not thin dash-dot')
            centers.append((geometry(l),l.get('data-view'),l.get('data-center-role','').split()))
        for k in PAPER_KEYS:
            check(k in p and isinstance(p[k],list),'R004',code,'missing list: '+k)
            if not p.get(k):
                reason=p.get('not_applicable',{}).get(k)
                check(bool(reason),'R005',code,'no evidence or exclusion: '+k)
        outlines={}
        for el in layers['GEOM-VISIBLE']:
            outlines.setdefault(el.get('data-view'),[]).extend(to_outline(el))
        profile=p.get('slot_profile','project-end-crosses')
        if profile not in {'project-end-crosses','GB-4458.4-fig30'}:raise ValueError('unrecognized slot profile')
        gb=profile=='GB-4458.4-fig30'
        slot_ids=set();slot_ends={};slot_groups={}
        for sl in p.get('slots',[]):
            si=(sl['view'],sl['id']);a,b,r,w,m,u,v=setup(sl)
            check(si not in slot_ids,'R070',code,f'duplicate slot identity: {si}')
            slot_ids.add(si);slot_ends.setdefault(sl['view'],[]).extend((a,b))
            shapes=outlines.get(sl['view'],[])+outlines.get(None,[])
            check(bool(shapes) and all(min(within(pt,*edge) for edge in shapes)<=.14 for pt in outline_probes(sl)),
                  'R071',code,f'final SVG geometry does not support obround declaration: {si}')
            required_axes=[('major_segment','slot-major')]
            if gb:
                check(axis_covers(sl['major_segment'],m,u,w/2+r+AXIS_OVERHANG),
                      'R072',code,f'slot major axis wrong or short: {si}')
            else:
                x,y,z=axes_status(sl,sl['major_segment'],sl['cap_a_segment'],sl['cap_b_segment'],overhang=AXIS_OVERHANG)
                check(x,'R072',code,f'slot major axis wrong or short: {si}')
                check(y and z,'R073',code,f'slot requires one transverse cross at each arc center: {si}')
                required_axes.extend([('cap_a_segment','slot-cap-a'),('cap_b_segment','slot-cap-b')])
            for field,role in required_axes:
                check(axis_role(centers,sl['view'],role,segment(sl[field])),'R074',code,f'{si} {role} absent from SVG centerline layer')
            slot_groups.setdefault(sl['dimension_group'],[]).append(sl)
        for group,items in slot_groups.items():
            tagged={}
            tagged_text={}
            for t in dim.iter(SVG+'text'):
                if t.get('data-slot-group')==group:
                    kind=t.get('data-slot-dimension')
                    tagged.setdefault(kind,[]).append(label_key(''.join(t.itertext())))
                    tagged_text.setdefault(kind,[]).append(t)
            for sl in items:
                for kind,good in dimension_status(sl,len(items)).items():
                    check(gb or good,'R076',code,f'{group}: displayed {kind} inconsistent with actual total slot geometry')
                    check(tagged.get(kind)==[label_key(sl[kind+'_label'])],'R077',code,
                          f'{group}: expected one independent source-style {kind} label in final SVG')
            members={s['id']:s for s in items}
            if gb:
                sl=items[0]
                reps=sl.get('representatives',{})
                rep=reps.get('length',sl['id'])
                qty_text=tagged.get('quantity',[])
                qty=qty_text[0] if len(qty_text)==1 else None
                gbslots=[]
                for x in items:
                    src=x['source_geometry']
                    scale=finite(x['model_scale'])
                    ends=tuple(map(point,src['cad_end_centers_mm']))
                    check(scale>0 and abs(dist_paper(x)-math.dist(*ends)*scale)<=EPS and
                          abs(x['radius_mm']-src['cad_radius_mm']*scale)<=EPS,
                          'R083',code,f'{group}: paper/model dimension mismatch')
                    gbslots.append(EndSlot(x['id'],ends,(src['cad_radius_mm'],)*2,
                        src.get('closed_straight_tangents')==2,bool(x.get('basis'))))
                reasons=check_group(gbslots,representative=rep,overall_label=sl['length_label'],
                       width_label=sl['width_label'],radius_label=sl['radius_label'],
                       quantity_label=qty,quantity_target=sl.get('quantity_target'))
                check(not reasons,'R082',code,f'{group}: {reasons}')
                if len(items)>1:
                    t=tagged_text.get('quantity',[])
                    owner=t[0].get('data-dimension-id') if len(t)==1 else None
                    guides=[point(list(map(float,re.findall(FLOAT,e.get('data-anchor','')))))
                        for e in dim.iter(SVG+'line') if owner and e.get('data-dimension-id')==owner
                        and e.get('data-slot-group')==group and e.get('data-slot-dimension')=='quantity'
                        and e.get('data-role')=='leader' and e.get('data-anchor')]
                    qa,qb,qr,*_=setup(members[rep])
                    check(len(guides)==1 and abs(within(guides[0],qa,qb)-qr)<=.10,
                          'R084',code,f'{group}: quantity leader does not attach to the representative slot')
            else:
                check(quantity_ok(tagged.get('quantity',[]),len(members)),'R082',code,
                      f'{group}: shared dimension label must identify the {len(members)} physical slots with {len(members)}处')

            for kind in ('radius','length','width'):
                sl=items[0]
                representative=sl.get('representatives',{}).get(kind,sl['id'])
                real=members.get(representative)
                meas=sl['measurements'][kind]
                raw=[point(z) for z in meas['measurement_anchors']]
                did=str(meas['dimension_id'])
                check(real is not None and measurement_anchors_ok(real,kind,raw),'R078',code,
                      f'{group}: {kind} must reference the real slot extremes, tangent sides or end arc')
                dimtext=tagged_text.get(kind,[])
                check(len(dimtext)==1 and dimtext[0].get('data-dimension-id')==did,
                      'R079',code,f'{group}: {kind} label does not belong to the measured geometry')
                svg_anchors=[point(list(map(float,re.findall(FLOAT,e.get('data-anchor','')))))
                             for e in dim.iter(SVG+'line')
                             if e.get('data-slot-group')==group and e.get('data-slot-dimension')==kind and
                                e.get('data-dimension-id')==did and e.get('data-anchor')]
                check(len(raw)==len(svg_anchors) and all(any(math.dist(a,b)<=EPS for b in svg_anchors) for a in raw),
                      'R080',code,f'{group}: {kind} anchors differ between projection evidence and final SVG')
                if kind=='radius' and real is not None:
                    center=point(meas['radial_center']);tip=point(meas['arrow_tip']);outer=point(meas['outer_endpoint'])
                    line=segment([center,outer])
                    already=[(e.get('data-role'),geometry(e)) for e in dim.iter(SVG+'line')
                             if e.get('data-slot-group')==group and e.get('data-slot-dimension')=='radius' and
                                e.get('data-dimension-id')==did]
                    check(any(math.dist(center,point(q))<=EPS for q in real['end_centers']) and
                          len(raw)==1 and math.dist(tip,raw[0])<=EPS and within(tip,*line)<=EPS and
                          math.dist(center,outer)>math.dist(center,tip)+EPS and
                          any(role=='radius-spoke' and equal_span(s,segment([center,tip])) for role,s in already) and
                          any(role=='leader' and equal_span(s,segment([tip,outer])) for role,s in already),
                          'R081',code,f'{group}: radius annotation is not a straight radial spoke through the arc center')

        for row in p.get('hole_rows',[]):
            ax=ROLES[row['orientation']]; ix=1 if ax=='H' else 0
            h=[point(q) for q in row['centers']];w=segment(row['axis_segment'])
            check(not any(math.dist(q,z)<=EPS for q in h for z in slot_ends.get(row['view'],[])),
                  'R075',code,'slot arc ends must not be counted as separate holes')
            check(len(set(h))>=2,'R031',code,'hole row has fewer than two distinct physical centers')
            at=(max(q[ix] for q in h)+min(q[ix] for q in h))*.5
            lo=min(q[1-ix] for q in h);hi=max(q[1-ix] for q in h)
            check(all(abs(q[ix]-at)<=EPS and within(q,*w)<=EPS for q in h) and
                  covers_axis(w,ax,at,(lo-AXIS_OVERHANG,hi+AXIS_OVERHANG)),
                  'R032',code,'hole row centers are not all on a continuous axis extending beyond both endpoints')
            check(axis_role(centers,row['view'],'hole-row',w),'R033',code,'hole axis evidence is absent from final SVG')
        for axis in p.get('symmetry_axes',[]):
            ax=ROLES[axis['orientation']];w=segment(axis['axis_segment'])
            lo,hi=sorted(map(finite,axis['required_extent']))
            check(covers_axis(w,ax,finite(axis['expected_at_mm']),(lo,hi)),
                  'R041',code,'symmetry axis displaced or short')
            err=finite(axis['mirrored_projection_error_mm'])
            check(0<=err<=.15 and bool(axis.get('basis')),'R042',code,'symmetry mirror verification failed')
            check(axis_role(centers,axis['view'],'symmetry',w),'R043',code,'symmetry evidence is absent from final SVG')
        texts=[label_key(''.join(t.itertext())) for t in dim.iter(SVG+'text')]
        labels=Counter(texts)
        used=set()
        declared_labels=Counter()
        for f in p.get('repeated_features',[]):
            label=label_key(f['label']); token=FEATURE.fullmatch(label)
            ids=[m['id'] for m in f['members']]
            count=len(set(ids))
            check(count==len(ids) and count>=1 and not used.intersection(ids),'R051',code,
                 f'duplicate or absent physical members: {label}')
            used.update(ids)
            check(bool(token) and int(token.group(1) or 1)==count and token.group(2)==f['kind'] and
                  abs(float(token.group(3))-finite(f['value_mm']))<.0005 and bool(f.get('basis')),
                  'R052',code,f'feature group/count does not match label: {label}')
            declared_labels[label]+=1
            check(labels[label]>=declared_labels[label],'R053',code,f'multiplier not present in final SVG: {label}')
        for text,count in labels.items():
            token=FEATURE.fullmatch(text)
            if token and token.group(1) and int(token.group(1))>1:
                check(declared_labels[text]==count,'R054',code,f'final multiplier lacks matching group evidence: {text}')
        outline=to_outline(layers['GEOM-VISIBLE'])+[s for s,_,_ in centers]
        check(bool(outline) and stat['anchor_count']>0 and stat['max_anchor_gap_mm']<=EPS,'R010',code,'missing or floating CAD anchor evidence')
        lines=[]
        theoretical=[]
        if gb:
            # Permit a theoretical dimension point only if two distinct guide ends
            # visibly intersect there and the guides return to the modeled outline.
            guides=[(l.get('data-view'),geometry(l)) for l in dim.iter(SVG+'line')
                    if l.get('data-role')=='theoretical-profile']
            for (view,(a,b)),(other,(c,d)) in combinations(guides,2):
                if view!=other:continue
                u=(b[0]-a[0],b[1]-a[1]);v=(d[0]-c[0],d[1]-c[1])
                if abs(u[0]*v[1]-u[1]*v[0])<.03:continue
                for x,y in ((a,b),(b,a)):
                    for z,w in ((c,d),(d,c)):
                        if math.dist(x,z)<=EPS and any(min(within(pt,*edge) for edge in outline)<=.12 for pt in (y,w)):
                            theoretical.append((view,x))
        anchor_count=0
        for l in dim.iter(SVG+'line'):
            owner=l.get('data-dimension-id')
            if l.get('data-role'):
                check(bool(owner),'R020',code,'dimension line missing annotation id')
                if owner:lines.append((owner,*geometry(l)))
            if l.get('data-anchor'):
                anchor_count+=1
                q=point(list(map(float,re.findall(FLOAT,l.get('data-anchor')))))
                check((outline and min(within(q,*s) for s in outline)<=EPS) or
                      any(v==l.get('data-view') and math.dist(q,t)<=EPS for v,t in theoretical),
                      'R011',code,f'SVG anchor is detached: {q}')
        check(anchor_count==stat['anchor_count'],'R012',code,f'anchor evidence incomplete: SVG {anchor_count}, CAD {stat["anchor_count"]}')
        crossings=sum(1 for (i,a,b),(j,c,d) in combinations(lines,2) if i!=j and cross(a,b,c,d))
        check(crossings==0 and stat['dimension_crossings']==0,'R021',code,f'{crossings} separate dimension paths cross in SVG')
        req=layers.get('ANN-REQUIREMENT')
        expected_notes=notes.get(code)
        check(bool(expected_notes) and req is not None,'R060',code,'missing drawing-specific requirements block or source')
        if expected_notes and req is not None:
            actual=''.join(''.join(t.itertext()) for t in req.iter(SVG+'text'))
            clean=lambda x:re.sub(r'\s+','',x)
            payload=''.join(f'{i}.{t}' for i,t in enumerate(expected_notes,1))
            check(clean(actual)==clean('技术要求'+payload),'R061',code,'requirements changed after formatting or from source')
        summary[code]=dict(svg_anchors=anchor_count,svg_dimension_crossings=crossings,hole_rows=len(p.get('hole_rows',[])),
                      symmetry_axes=len(p.get('symmetry_axes',[])),slots=len(p.get('slots',[])),repeat_groups=len(p.get('repeated_features',[])))
    return dict(passed=not fail,violations=fail,pages=summary,sha256=files)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('release',type=Path);p.add_argument('--out',type=Path)
    q=p.parse_args()
    try:r=validate_release(q.release)
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError) as e:r={'passed':False,'violations':[{'code':'R000','reason':str(e)}]}
    t=json.dumps(r,ensure_ascii=False,indent=2)
    if q.out:q.out.write_text(t+'\n',encoding='utf-8')
    else:print(t)
    return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
