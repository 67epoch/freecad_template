#!/usr/bin/env python3
"""Run the semantic and layout gates on a normalized TechDraw adapter JSON payload."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from dimension_integrity import DimensionRecord, lint
from dimension_policy import Placement
from zone_balance import Zone, ZonePreference, ZonePolicy
from layout_fallback import (
    BlockedLayout, Candidate, Contact, Keepout, Meaning, Sheet, Stage, solve_fallback,
)

def run(payload):
    if payload.get('schema')!='techdraw-planning/v1':
        raise ValueError('expected techdraw-planning/v1')
    ds=[DimensionRecord(**d) for d in payload['dimensions']]
    if not ds:
        raise ValueError('empty dimension list')
    err=lint(ds)
    if err:return {'passed':False,'phase':'dimension_integrity','findings':err}
    mm=[Meaning(**s) for s in payload['meaning']]
    dr={d.id:(d.feature_id,d.role,d.text) for d in ds}
    mr={d.id:(d.feature_id,d.role,d.text) for d in mm}
    if dr!=mr:
        raise ValueError('layout meanings must match checked dimension ID, feature, role and exact writing')
    sheets=[]
    for x in payload['sheets']:
        y=dict(x)
        y['stage']=Stage[y['stage']]
        y['keepouts']=tuple(Keepout(**z) for z in x['keepouts'])
        y['candidates']={}
        if x.get('zone_policy') is not None:
            raw=dict(x['zone_policy'])
            raw['zones']=tuple(Zone(**z) for z in raw['zones'])
            raw['preferences']=tuple(ZonePreference(**s) for s in raw['preferences'])
            y['zone_policy']=ZonePolicy(**raw)
        for id,options in x['candidates'].items():
            group=[]
            for option in options:
                opt=dict(option)
                opt['stage']=Stage[opt['stage']]
                opt['placement']=Placement(**opt['placement'])
                opt['contacts']=tuple(Contact(**t) for t in opt.get('contacts',[]))
                group.append(Candidate(**opt))
            y['candidates'][id]=group
        sheets.append(Sheet(**y))
    try:
        r=solve_fallback(mm,sheets,approved_formats=tuple(payload['approved_formats']))
    except BlockedLayout as e:
        return {'passed':False,'phase':'layout','reason':str(e),'attempts':e.attempts}
    return {'passed':True,'phase':'layout_plan_only','stage':r.stage.name,'sheet':r.sheet_id,
            'chosen':{key:asdict(v) for key,v in r.placements.items()},'attempts':r.attempts,
            'release_after':['independent_rendered_SVG_clearance','rendered_and_native_geometry_gate']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fixture',type=Path)
    p.add_argument('--out',type=Path)
    q=p.parse_args()
    try:
        data=run(json.loads(q.fixture.read_text(encoding='utf-8')))
    except (KeyError,TypeError,ValueError,OSError) as e:
        data={'passed':False,'phase':'invalid_input','reason':str(e)}
    text=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if q.out:q.out.write_text(text,encoding='utf-8')
    else:print(text,end='')
    return 0 if data['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
