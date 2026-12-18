"""Regional distribution policy. Hard geometric clearance is not softened."""
from dataclasses import dataclass
from math import dist, isfinite

@dataclass(frozen=True)
class Zone:
    name:str
    bounds:tuple
    comfortable_count:int
    max_count:int

@dataclass(frozen=True)
class ZonePreference:
    annotation_id:str
    preferred:tuple=()
    pinned:str|None=None

@dataclass(frozen=True)
class ZonePolicy:
    zones:tuple
    preferences:tuple
    density_weight:float=2.0
    redirect_weight:float=1.0
    leader_weight:float=.045

    def validate(self,annotation_ids):
        zones={z.name:z for z in self.zones}
        if not zones or len(zones)!=len(self.zones):raise ValueError('missing or duplicate annotation zones')
        if any(not isfinite(w) or w<0 for w in (self.density_weight,self.redirect_weight,self.leader_weight)):
            raise ValueError('zone weights must be finite and nonnegative')
        for z in self.zones:
            if len(z.bounds)!=4 or not all(isfinite(a) for a in z.bounds):
                raise ValueError('invalid zone bounds')
            x,y,r,b=z.bounds
            if x>=r or y>=b or not isinstance(z.comfortable_count,int) or not isinstance(z.max_count,int) or not 0<z.comfortable_count<=z.max_count:
                raise ValueError(f'invalid zone capacity or bounds: {z.name}')
        prefs={p.annotation_id:p for p in self.preferences}
        if len(prefs)!=len(self.preferences) or not set(prefs)<=set(annotation_ids):
            raise ValueError('duplicate or unrecognized zone preference')
        for p in prefs.values():
            if (p.pinned is not None and p.pinned not in zones) or not set(p.preferred)<=set(zones):
                raise ValueError('unrecognized pinned/preferred zone')

    def objection(self,id,placement):
        zones={z.name:z for z in self.zones}
        zone=zones.get(placement.zone)
        if zone is None:return f'no registered zone for {placement.name}'
        a,b,c,d=zone.bounds
        # Do not let a label straddle zones to bypass the capacity rule.
        if any(not(a<=x<=c and b<=y<=d) for x,y in placement.box):
            return f'ink extends outside assigned zone {zone.name}'
        p=next((f for f in self.preferences if f.annotation_id==id),None)
        if p and p.pinned is not None and placement.zone!=p.pinned:
            return f'dimension is pinned in {p.pinned}'
        return None

    def within_capacity(self,selected):
        for z in self.zones:
            if sum(p.zone==z.name for p in selected.values())>z.max_count:return False
        return True

    def soft_cost(self,placements):
        # Empty areas are not errors; discourage overload and unnecessarily long leaders.
        prefs={p.annotation_id:p for p in self.preferences}
        score=0.
        for z in self.zones:
            count=sum(p.zone==z.name for p in placements.values())
            score+=self.density_weight*max(0,count-z.comfortable_count)**2
        for id,p in placements.items():
            pref=prefs.get(id)
            if pref and pref.preferred:
                rank=(pref.preferred.index(p.zone) if p.zone in pref.preferred else len(pref.preferred))
                score+=self.redirect_weight*rank
            score+=self.leader_weight*sum(dist(a,b) for a,b in p.leaders)
        return score
