"""Paper-space geometry for straight obround slots (not arc/key/open slots)."""
import math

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

def axes_status(slot, major, minor,*,overhang=.5):
    a,b,r,w,m,u,v=setup(slot)
    return axis_covers(major,m,u,w/2+r+overhang),axis_covers(minor,m,v,r+overhang)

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
