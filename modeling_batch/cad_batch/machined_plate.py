"""Native subtractive plate features, independent of drawing and CAD filenames."""
from dataclasses import dataclass
from math import dist, isfinite, pi

from .modeling import Circle, Figure, Plane, Point2, _closed, _imports, _sketch


@dataclass(frozen=True, slots=True)
class FlatCounterbores:
    """Parallel through bores with cylindrical recesses, from the +Z stock face."""

    centers: tuple[Point2, ...]
    pilot_radius_mm: float
    recess_radius_mm: float
    recess_depth_mm: float

    def validate(self, stock_mm: float) -> None:
        p, r, d = self.pilot_radius_mm, self.recess_radius_mm, self.recess_depth_mm
        if (not self.centers or not all(map(isfinite, (p, r, d, stock_mm)))
                or not (0 < p < r and 0 < d < stock_mm)):
            raise ValueError("counterbore needs defined centers and a positive residual wall")
        for i, a in enumerate(self.centers):
            if len(a) != 2 or not all(map(isfinite, a)):
                raise ValueError("invalid counterbore center")
            if any(dist(a, b) <= 2*r for b in self.centers[:i]):
                raise ValueError("counterbores must not overlap or touch")


def _subtract(body, sketch, name: str, depth: float, reversed: bool):
    document, prior = body.Document, body.Tip
    if prior == sketch:
        raise ValueError("previous solid was not retained before creating the profile")
    feature = body.newObject("PartDesign::Pocket", name)
    feature.Profile = sketch
    feature.Length = depth
    feature.Refine = True
    feature.Reversed = reversed
    document.recompute()
    sketch.Visibility = False
    if prior:
        prior.Visibility = False
    _closed(body)
    return feature


def apply_counterbores(body, group: FlatCounterbores, stock_mm: float):
    """Call on uncut stock with its bottom at Z=0; reject partial or clipped holes."""
    group.validate(stock_mm)
    A, Part = _imports()
    stock = _closed(body)
    if abs(stock.BoundBox.ZMin) > 1e-6 or abs(stock.BoundBox.ZMax-stock_mm) > 1e-6:
        raise ValueError("counterbore stock does not match declared Z datums")
    # Verify both cylindrical removal volumes against the input before any edit.
    for x,y in group.centers:
        for radius, depth in ((group.pilot_radius_mm, stock_mm),
                              (group.recess_radius_mm, group.recess_depth_mm)):
            tool = Part.makeCylinder(radius, depth, A.Vector(x, y, stock_mm-depth))
            if abs(stock.common(tool).Volume-pi*radius**2*depth) > 1e-5:
                raise ValueError("counterbore exits the contour or overlaps a pre-existing cut")
    output = []
    for name, radius, depth in (("ThroughHoles", group.pilot_radius_mm, stock_mm),
                                ("Counterbores", group.recess_radius_mm, group.recess_depth_mm)):
        prior = body.Tip
        sketch = body.newObject("Sketcher::SketchObject", name+"Profile")
        sketch.Placement.Base = A.Vector(0., 0., stock_mm)
        for x,y in group.centers:
            sketch.addGeometry(Part.Circle(A.Vector(x, y, 0.), A.Vector(0, 0, 1), radius), False)
        body.Tip = prior
        output.append(_subtract(body, sketch, name, depth, False))
    return tuple(output)


def apply_section_pocket(body, *, figure: Figure, plane: Plane, depth_mm: float,
                         reversed: bool = False):
    """Cut an explicitly sourced side profile, such as a full-width bevel."""
    if not isfinite(depth_mm) or depth_mm <= 0:
        raise ValueError("a positive source-backed depth is required")
    u,v,n = plane.u,plane.v,plane.normal
    if not all(map(isfinite, (*plane.origin,*u,*v,*n))):
        raise ValueError('non-finite section frame')
    cross = tuple(u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3] for i in range(3))
    if dist(cross,n)>1e-7 or any(abs(sum(x*x for x in axis)-1)>1e-7 for axis in (u,v,n)):
        raise ValueError('section frame must be orthonormal and right handed')
    volume = _closed(body).Volume
    prior = body.Tip
    sketch = _sketch(body, "SectionPocketProfile", figure, plane)
    body.Tip = prior
    feature = _subtract(body, sketch, "SectionPocket", depth_mm, reversed)
    if volume - _closed(body).Volume <= 1e-7:
        raise ValueError("section pocket does not remove material")
    return feature



@dataclass(frozen=True, slots=True)
class FlatCountersinks:
    """Conical entrances on through bores, from the +Z stock face."""

    centers: tuple[Point2, ...]
    pilot_radius_mm: float
    mouth_radius_mm: float
    included_angle_deg: float

    def depth(self, stock_mm: float) -> float:
        from math import radians, tan

        p,r,a=self.pilot_radius_mm,self.mouth_radius_mm,self.included_angle_deg
        if (not self.centers or not all(map(isfinite,(p,r,a,stock_mm))) or
                not (0<p<r and 0<a<180 and stock_mm>0)):
            raise ValueError("countersink requires finite radii, angle and full thickness")
        depth=(r-p)/tan(radians(a)/2)
        if not 0<depth<stock_mm:
            raise ValueError("countersink leaves no positive through-hole land")
        for i,(x,y) in enumerate(self.centers):
            if not all(map(isfinite,(x,y))) or any(dist((x,y),q)<=2*r for q in self.centers[:i]):
                raise ValueError("countersinks overlap or have invalid centres")
        return depth


def apply_countersinks(body, group: FlatCountersinks, stock_mm: float):
    """Make uniform precise native through and tapered Pocket features.

    The host must be uncut at the requested points. No hole dimensions,
    plate stock, angle or countersink side are inferred.
    """
    A,Part=_imports()
    depth=group.depth(stock_mm)
    stock=_closed(body)
    bb=stock.optimalBoundingBox(False,False)
    if max(abs(bb.ZMin),abs(bb.ZMax-stock_mm))>1e-6:
        raise ValueError("countersink stock Z datums differ")
    p,r=group.pilot_radius_mm,group.mouth_radius_mm
    for x,y in group.centers:
        # Conservative exact containment in the full cylinder of the larger entrance.
        probe=Part.makeCylinder(r,stock_mm,A.Vector(x,y,0))
        if abs(stock.common(probe).Volume-probe.Volume)>1e-5:
            raise ValueError("countersink reaches the exterior or previous geometry")
    result=[]
    for name,radius,length,taper in (
        ("ThroughHoles",p,stock_mm,0.),
        ("Countersinks",r,depth,-group.included_angle_deg/2),
    ):
        doc=body.Document
        prior=body.Tip
        sketch=body.newObject("Sketcher::SketchObject",name+"Profile")
        sketch.Placement.Base=A.Vector(0,0,stock_mm)
        sketch.addGeometry([Part.Circle(A.Vector(x,y,0),A.Vector(0,0,1),radius)
                            for x,y in group.centers],False)
        body.Tip=prior
        obj=body.newObject("PartDesign::Pocket",name)
        obj.Profile=sketch;obj.Length=length;obj.TaperAngle=taper;obj.Refine=True
        doc.recompute();sketch.Visibility=False;prior.Visibility=False
        _closed(body);result.append(obj)
    removed=len(group.centers)*pi*(p*p*(stock_mm-depth)+(r*r+r*p+p*p)*depth/3)
    if abs(stock.Volume-body.Shape.Volume-removed)>max(1e-5,removed*1e-8,min(.001,stock.Volume*5e-10)):
        raise ValueError("computed countersink volume and analytic reference disagree")
    return tuple(result)
