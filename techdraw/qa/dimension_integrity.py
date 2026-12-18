"""Semantic checks before geometric candidate generation; not a standards certificate."""
from dataclasses import dataclass
from math import isfinite

MANUFACTURING_SOURCES={'source_drawing','reviewed_design_model','approved_change'}
SUPPLEMENTAL_SOURCES=MANUFACTURING_SOURCES|{'derived_verified'}
CONTEXT_ROLES={'radius_marker','quantity','datum_marker','surface_texture_marker'}

@dataclass(frozen=True)
class DimensionRecord:
    id:str
    feature_id:str
    role:str
    view:str
    source:str
    source_ref:str
    text:str
    model_mm:float|None=None
    reference_only:bool=False
    tolerance:tuple|None=None
    tolerance_source_ref:str=''
    datum_pair:tuple=()
    axis:str=''
    true_size:bool=True
    approved_projection_note:str=''
    control_key:str='' # same dimension across multiple views must share stable key

def lint(records):
    """Return structured findings for unpublishable or inconsistent controls."""
    out=[];control={};ids=set();chains={}
    def bad(code,d,detail):out.append(dict(code=code,dimension=d.id,detail=detail))
    for d in records:
        if not all((d.id,d.feature_id,d.role,d.view,d.text)):
            bad('DIM01',d,'missing ID, feature, role, view or text')
        if d.id in ids:bad('DIM02',d,'duplicate dimension ID')
        ids.add(d.id)
        if not d.source_ref or d.source not in (SUPPLEMENTAL_SOURCES if d.reference_only else MANUFACTURING_SOURCES):
            bad('DIM03',d,'manufacturing value needs an approved source; derived data must be reference-only unless ratified')
        if not d.true_size and not d.approved_projection_note and d.role not in CONTEXT_ROLES:
            bad('DIM04',d,'view does not show true dimension; use suitable projection or verified annotation')
        if d.reference_only and d.role not in CONTEXT_ROLES and not(d.text.startswith('(') and d.text.endswith(')')):
            bad('DIM05',d,'reference dimension needs clear parenthesized presentation')
        if d.tolerance is not None:
            if len(d.tolerance)!=2 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) for x in d.tolerance) or d.tolerance[0]>d.tolerance[1] or not d.tolerance_source_ref:
                bad('DIM06',d,'tolerance must have ordered finite deviations with independent approval source')
        if d.role not in CONTEXT_ROLES and (isinstance(d.model_mm,bool) or not isinstance(d.model_mm,(int,float)) or not isfinite(d.model_mm) or d.model_mm<=0):
            bad('DIM07',d,'missing or invalid physical dimension')
        if not d.reference_only and d.role not in CONTEXT_ROLES:
            key=d.control_key or (d.feature_id,d.role)
            if key in control:
                prior=control[key]
                same=(d.model_mm==prior.model_mm and d.tolerance==prior.tolerance)
                bad('DIM08',d,('redundant' if same else 'contradictory')+' duplicate control of '+prior.id)
            control[key]=d
        if d.datum_pair:
            if len(d.datum_pair)!=2 or d.datum_pair[0]==d.datum_pair[1] or not all(d.datum_pair) or d.axis not in {'X','Y','Z'}:
                bad('DIM09',d,'invalid linear datum pair or model axis')
            elif not d.reference_only and d.model_mm is not None and isinstance(d.model_mm,(float,int)) and isfinite(d.model_mm):
                chains.setdefault(d.axis,[]).append(d)
    # Closed linear dimension chains are over-constrained unless one value is only for reference.
    # Datum nodes are CAD semantic IDs (not text labels); cross-view duplicates cannot bypass the chain check.
    for axis,edge_list in chains.items():
        parent={}
        def root(n):
            while parent.get(n,n)!=n:n=parent[n]
            return n
        for d in edge_list:
            a,b=map(root,d.datum_pair)
            if a==b:bad('DIM10',d,f'closed controlling dimension chain on {axis}; remove dependent control or make it a reference')
            else:parent[a]=b
    return out
