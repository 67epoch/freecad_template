#!/usr/bin/env python3
"""Read a finished PDF independently; compare paper and literal positioned SVG annotations."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

import fitz

try:
    from .visual_clearance import NS, ROTATE, font_family_verified, query_ink, rotate_box
except ImportError:
    from visual_clearance import NS, ROTATE, font_family_verified, query_ink, rotate_box

MM_PER_PT = 25.4 / 72.0
DEFAULT_LAYERS = ('DIMENSIONS', 'ANN-REQUIREMENT')
DEFAULT_MATCH_MM = 1.10
PAPER_TOL_MM = 0.12
LIMITS = (
    'Only real, extractable PDF text is compared; outlined/rasterized or non-searchable labels fail the text check.',
    'Glyph content, direction, approximate position, and per-occurrence uniqueness are checked; font metrics are not an exact glyph-outline comparison.',
    'Vector arrows, diameter symbols drawn as geometry, CAD geometry/associativity, cutoffs outside tested text, drawing semantics, and print color are not certified.',
    'Optional PDF OCG checks verify catalog names only, not membership or per-layer visibility; unrelated extra PDF text is not rejected.',
)

def normalized(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', s) if not c.isspace())

def canonical_font(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'^[A-Z]{6}\+', '', s).lower())

@dataclass(frozen=True)
class Label:
    literal: str
    key: str
    group: str
    ident: str | None
    direction: tuple[float,float]
    center: tuple[float,float]

@dataclass(frozen=True)
class Line:
    key: str
    glyphs: tuple[tuple[float,float,float,float], ...]
    direction: tuple[float,float]

def near_candidate_spans(line, key):
    """Yield literal matches as distinct character spans; never join across PDF lines."""
    start = 0
    while (i := line.key.find(key, start)) != -1:
        j = i+len(key)
        if key.isdecimal():
            # A label ‘15’ cannot match its substring inside a separate ‘215’.
            if (i and line.key[i-1].isdecimal()) or (j < len(line.key) and line.key[j].isdecimal()):
                start=i+1
                continue
        chars=line.glyphs[i:j]
        bbox=(min(c[0] for c in chars),min(c[1] for c in chars),
              max(c[2] for c in chars),max(c[3] for c in chars))
        yield i,j,((bbox[0]+bbox[2])/2,(bbox[1]+bbox[3])/2)
        start=i+1

def pdf_lines(page):
    result=[]
    # Do not clip at CropBox: reject off-page labels with a dedicated geometric check.
    raw=page.get_text('rawdict', sort=False,clip=fitz.Rect(-1.e5,-1.e5,1.e5,1.e5),
                      flags=fitz.TEXTFLAGS_RAWDICT & ~fitz.TEXT_PRESERVE_IMAGES)
    for block in raw['blocks']:
        for ln in block.get('lines', ()):
            glyphs=[];letters=[]
            for sp in ln.get('spans', ()):
                for c in sp.get('chars', ()):
                    ss=normalized(c['c'])
                    if not ss:continue
                    letters.append(ss)
                    glyphs.extend([tuple(v*MM_PER_PT for v in c['bbox'])] * len(ss))
            if letters:result.append(Line(''.join(letters),tuple(glyphs),tuple(ln['dir'])))
    return result

def svg_labels(svg,layers,inkscape):
    root=ET.parse(svg).getroot()
    view_box=tuple(float(x) for x in root.get('viewBox','').replace(',',' ').split())
    def dim(key):
        val=root.get(key,'')
        if not re.fullmatch(r'\d+(?:\.\d+)?mm',val):raise ValueError('SVG paper must explicitly use millimetres')
        return float(val[:-2])
    width=dim('width');height=dim('height')
    if view_box!=(0.,0.,width,height):raise ValueError('SVG requires a zero-origin mm viewBox')
    found=set(); rows=[]
    for g in root:
        layer=g.get('id')
        if layer not in layers:continue
        if g.get('display')=='none' or 'display:none' in g.get('style','').replace(' ',''):
            raise ValueError(f'specified SVG layer is hidden: {layer}')
        if g.get('transform') or g.findall(NS+'g'):
            raise ValueError(f'nested or transformed groups not supported for text verification: {layer}')
        found.add(layer)
        for n in g.findall(NS+'text'):
            text=''.join(n.itertext()).strip()
            if normalized(text):rows.append((n,layer,text))
    if found!=set(layers):raise ValueError(f'missing requested SVG layer(s): {sorted(set(layers)-found)}')
    if not rows:raise ValueError('no SVG text labels to check')
    fonts=sorted({n.get('font-family','') for n,_,_ in rows})
    if '' in fonts or not all(font_family_verified(f) for f in fonts):
        raise ValueError(f'SVG label font cannot be measured exactly: {fonts}')
    ink=query_ink([n for n,_,_ in rows],root,inkscape)
    labels=[]
    for i,(n,layer,text) in enumerate(rows):
        xf=n.get('transform')
        ang=0.
        if xf:
            match=ROTATE.fullmatch(xf)
            if not match:raise ValueError(f'unsupported label transform: {xf}')
            ang=math.radians(float(match[1]))
        p=rotate_box(ink[i],xf)
        center=(sum(q[0] for q in p)/4,sum(q[1] for q in p)/4)
        labels.append(Label(text,normalized(text),layer,n.get('data-dimension-id') or n.get('id'),
                            (math.cos(ang),math.sin(ang)),center))
    return width,height,labels

def unique_matches(candidates):
    """Maximum pairing for genuine, non-overlapping occurrences in PDF extracted lines."""
    owners={}; chosen={}
    def add(label,seen):
        for item,*_ in candidates[label]:
            if item in seen:continue
            seen.add(item)
            conflicts=[key for key in owners if key[0]==item[0] and key[1]<item[2] and item[1]<key[2]]
            # More than one conflicting candidate cannot be repaired by a single augment.
            if len(conflicts)>1:continue
            if not conflicts:
                owners[item]=label;chosen[label]=item;return True
            q=conflicts[0]
            if q in seen:continue
            other=owners.pop(q)
            # Reserve the new interval while relocating the old one; overlapping
            # substrings may have different keys but cannot reuse these glyphs.
            owners[item]=label
            if add(other,seen|{q}):
                chosen[label]=item;return True
            owners.pop(item);owners[q]=other
        return False
    for label in sorted(candidates,key=lambda i:len(candidates[i])):
        add(label,set())
    return chosen

def audit(svg,pdf,*,layers=DEFAULT_LAYERS,page=1,expected_pages=1,
          label_tolerance_mm=DEFAULT_MATCH_MM,required_fonts=(),required_ocgs=(),inkscape='inkscape'):
    """Return JSON-ready result. Page is one-based; paper is checked on every PDF page."""
    if isinstance(layers,str):raise TypeError('layers must be a sequence, not a string')
    if not 0 < label_tolerance_mm <= 2 or not 1 <= page <= expected_pages:
        raise ValueError('invalid text tolerance, expected page count, or target page')
    w,h,labels=svg_labels(Path(svg),layers,inkscape)
    issues=[];matches=[]
    def fail(code,**details):issues.append(dict(code=code,**details))
    with fitz.open(pdf) as doc:
        if not doc.is_pdf or doc.needs_pass:
            raise ValueError('not an accessible PDF')
        if len(doc)!=expected_pages:fail('PDF01',message='unexpected total page count',expected=expected_pages,actual=len(doc))
        paper=[]
        for p in doc:
            actual=[p.rect.width*MM_PER_PT,p.rect.height*MM_PER_PT]
            media=[p.mediabox.width*MM_PER_PT,p.mediabox.height*MM_PER_PT]
            paper.append(dict(page=p.number+1,paper_mm=actual,media_mm=media,rotation=p.rotation))
            if (max(abs(a-b) for a,b in zip(actual,(w,h)))>PAPER_TOL_MM or
                    max(abs(a-b) for a,b in zip(media,(w,h)))>PAPER_TOL_MM or p.rotation):
                fail('PDF02',page=p.number+1,message='PDF paper, CropBox, or rotation differs from expected SVG sheet',
                     expected_mm=[w,h],actual_mm=actual,media_mm=media,rotation=p.rotation)
        ocgs=sorted(v['name'] for v in doc.get_ocgs().values())
        for key in required_ocgs:
            if not any(v==key or v.startswith(key+' · ') for v in ocgs):
                fail('PDF07',message='required OCG absent',expected=key)
        if page<=len(doc):
            p=doc[page-1]
            fs=[]
            for row in p.get_fonts(full=True):
                extracted=doc.extract_font(row[0]) if row[0] else ('','','',b'')
                fs.append(dict(name=row[3],embedded=bool(extracted[3])))
            for required in required_fonts:
                if not any(f['embedded'] and canonical_font(f['name'])==canonical_font(required) for f in fs):
                    fail('PDF06',message='exact required embedded font absent from PDF page',expected=required)
            lines=pdf_lines(p)
            possible={};near={}
            cos_min=math.cos(math.radians(12))
            for i,label in enumerate(labels):
                possible[i]=[];near[i]=[]
                for k,ln in enumerate(lines):
                    along=sum(x*y for x,y in zip(ln.direction,label.direction))
                    for b,e,q in near_candidate_spans(ln,label.key):
                        d=math.dist(q,label.center)
                        near[i].append((d,along,q))
                        if d<=label_tolerance_mm and along>=cos_min and 0<=q[0]<=w and 0<=q[1]<=h:
                            possible[i].append(((k,b,e),d,q))
                possible[i].sort(key=lambda e:e[1])
            assigned=unique_matches(possible)
            for i,lab in enumerate(labels):
                d=dict(text=lab.literal,svg_layer=lab.group,dimension_id=lab.ident,
                       expected_ink_center_mm=[round(v,4) for v in lab.center])
                chosen=assigned.get(i)
                if chosen is not None:
                    _,gap,q=next(row for row in possible[i] if row[0]==chosen)
                    matches.append(dict(d,pdf_text_box_center_mm=[round(v,4) for v in q],center_gap_mm=round(gap,4)))
                else:
                    closest=min(near[i],default=None)
                    fail('PDF03' if not closest else 'PDF04',**d,
                         message='literal searchable PDF text absent' if not closest else
                         'no unique matching PDF label at the required position/direction',
                         nearest_candidate=([round(closest[0],4),round(closest[1],4)] if closest else None))
        else:
            fs=[]
            fail('PDF05',message='target PDF page absent',page=page)
    return dict(passed=not issues,svg=str(svg),pdf=str(pdf),page=page,expected_pages=expected_pages,
                paper=paper,default_scope=list(layers),label_tolerance_mm=label_tolerance_mm,
                expected_label_count=len(labels),matched_label_count=len(matches),matches=matches,
                fonts=fs,optional_content_groups=ocgs,violations=issues,limits=list(LIMITS))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('svg',type=Path);p.add_argument('pdf',type=Path)
    p.add_argument('--layer',action='append',help='Repeat to override the default two text layers.')
    p.add_argument('--page',type=int,default=1);p.add_argument('--expected-pages',type=int,default=1)
    p.add_argument('--label-tolerance-mm',type=float,default=DEFAULT_MATCH_MM)
    p.add_argument('--require-font',action='append',default=[])
    p.add_argument('--require-ocg',action='append',default=[])
    p.add_argument('--inkscape',default='inkscape');p.add_argument('--out',type=Path)
    q=p.parse_args()
    try:
        d=audit(q.svg,q.pdf,layers=q.layer or DEFAULT_LAYERS,page=q.page,expected_pages=q.expected_pages,
                label_tolerance_mm=q.label_tolerance_mm,required_fonts=q.require_font,
                required_ocgs=q.require_ocg,inkscape=q.inkscape)
    except (TypeError,ValueError,KeyError,OSError,ET.ParseError,RuntimeError,subprocess.SubprocessError) as e:
        d=dict(passed=False,violations=[dict(code='PDF00',message=str(e))],limits=list(LIMITS))
    text=json.dumps(d,ensure_ascii=False,indent=2)+'\n'
    if q.out:q.out.write_text(text,encoding='utf8')
    else:print(text,end='')
    return 0 if d['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
