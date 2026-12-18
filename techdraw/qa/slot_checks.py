"""Paper-space geometry for straight obround slots (not arc/key/open slots)."""
import math
import re

def _pt(q):
    if not isinstance(q,(tuple,list)) or len(q)!=2 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in q):
        raise ValueError('slot coordinates must be finite XY numbers')
    return tuple(map(float,q))

def setup(slot):
    a,b=map(_pt,slot['end_centers'])
    radius=slot['radius_mm']
    if isinstance(radius,bool) or not isinstance(radius,(int,float)) or not math.isfinite(radius) or radius<=0:
        raise ValueError('slot end radius must be positive, in paper mm')
    w=math.dist(a,b)
    if w<=.05:raise ValueError('coincident end centers: not a straight obround slot')
    u=tuple((b[i]-a[i])/w for i in range(2));v=(-u[1],u[0]);m=tuple((a[i]+b[i])/2 for i in range(2))
    return a,b,float(radius),w,m,u,v

def _dot(a,b):return a[0]*b[0]+a[1]*b[1]

def _delta(a,b):return tuple(a[i]-b[i] for i in range(2))

def axis_covers(line,m,d,w,*,tol=.05):
    s,t=map(_pt,line);normal=(-d[1],d[0])
    ends=(_delta(s,m),_delta(t,m));ab=sorted(_dot(e,d) for e in ends)
    return (all(abs(_dot(e,normal))<=tol for e in ends)
            and ab[0]<=-w+tol and ab[1]>=w-tol)

def axes_status(slot, major, cap_a, cap_b, *, overhang=.5):
    """The shared major line plus one transverse cross at EACH arc center."""
    a,b,r,w,m,u,v=setup(slot)
    return (axis_covers(major,m,u,w/2+r+overhang),
            axis_covers(cap_a,a,v,r+overhang),
            axis_covers(cap_b,b,v,r+overhang))

def dimension_status(slot, slots_in_group=1):
    """Compare source-style display values against physical overall dimensions."""
    _,_,r,span,_,_,_=setup(slot)
    scale=slot['model_scale']
    if isinstance(scale,bool) or not isinstance(scale,(int,float)) or not math.isfinite(scale) or scale<=0:
        raise ValueError('slot drawing scale must be positive')
    pat=r'(?:\d+(?:\.\d+)?|\.\d+)'
    result={}
    for kind,value in [('length',(span+2*r)/scale),('width',2*r/scale)]:
        label=slot[kind+'_label'].strip()
        result[kind]=bool(re.fullmatch(pat,label)) and abs(float(label)-value)<=.02
    tag=re.fullmatch(rf'(?:(\d+)\s*[×xX]\s*)?R(?:\s*({pat}))?',slot['radius_label'].strip())
    result['radius']=bool(tag) and (
        int(tag[1])==2*slots_in_group if tag[1] else slots_in_group==1
    ) and (not tag[2] or abs(float(tag[2])-r/scale)<=.02)
    return result

def outline_probes(slot):
    """Sample the two half-circular ends and the interior of both tangent straights."""
    a,b,r,w,m,u,v=setup(slot)
    pts=[]
    for center,sign in [(a,-1),(b,1)]:
        for i in range(-3,4):
            theta=i*math.pi/8
            pts.append(tuple(center[k]+r*(sign*math.cos(theta)*u[k]+math.sin(theta)*v[k]) for k in range(2)))
    for sign in (-1,1):
        for t in (.18,.4,.6,.82):
            pts.append(tuple(a[k]+t*(b[k]-a[k])+sign*r*v[k] for k in range(2)))
    return pts

def measurement_anchors_ok(slot, kind, anchors,*,tol=.07):
    a,b,r,w,m,u,v=setup(slot)
    points=list(map(_pt,anchors))
    if kind=='radius':
        return len(points)==1 and any(
            abs(math.dist(points[0],cap)-r)<=tol and sign*_dot(_delta(points[0],cap),u)>=-tol
            for cap,sign in ((a,-1),(b,1)))
    if len(points)!=2:
        return False
    projected=sorted((_dot(_delta(q,m),u),_dot(_delta(q,m),v)) for q in points)
    if kind=='length':
        return (abs(projected[0][0]+w/2+r)<=tol and abs(projected[1][0]-w/2-r)<=tol
                and all(abs(cross)<=tol for along,cross in projected))
    if kind=='width':
        across=sorted(t[1] for t in projected)
        return (abs(across[0]+r)<=tol and abs(across[1]-r)<=tol
                and all(abs(along)<=w/2+tol for along,cross in projected))
    raise ValueError(f'unknown slot dimension kind: {kind}')

def quantity_ok(labels, physical_count):
    """A shared callout explicitly names how many identical slots it covers."""
    if physical_count<=0:
        return False
    q=[re.sub(r"\s+", "", x) for x in labels]
    return q in ([], ['1处']) if physical_count==1 else q==[f'{physical_count}处']
