"""Approved A4 geometry, extended to the requested landscape paper sizes."""
from dataclasses import dataclass

A4_SIZE=(210,297)
A4_PAGE=(.423,.593,209.550,296.376)
A4_FRAME=(25.315,5.588,204.555,291.380)

@dataclass(frozen=True)
class Format:
    name: str
    width: int
    height: int
    countersign_y: tuple[float,...]
    cross_y: tuple[float,float]

    @property
    def prefix(self):
        return self.name + ("_Portrait" if self.name=="A4" else "_Landscape")

    def extend(self, rect):
        l,t,r,b=rect
        return l,t,round(r+self.width-A4_SIZE[0],3),round(b+self.height-A4_SIZE[1],3)

    @property
    def outer_svg(self):
        return self.extend(A4_PAGE)

    @property
    def inner_svg(self):
        return self.extend(A4_FRAME)

    @property
    def bottom_margin(self):
        return round(self.height-self.inner_svg[3],3)

def rows(top):
    return tuple(top+7*i for i in range(13))

FORMATS={
    "A1": Format("A1",841,594,rows(255.0),(136.7,434.5)),
    "A2": Format("A2",594,420,rows(168.0),(101.1,301.8)),
    "A3": Format("A3",420,297,rows(89.0),(61.2,200.6)),
    "A4": Format("A4",210,297,
        (89.239,96.224,103.166,110.151,117.136,124.079,131.064,
         138.049,144.992,151.977,158.962,165.904,172.889),
        (61.341,200.787)),
}
