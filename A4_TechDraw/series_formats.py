"""A1–A3 landscape paper sizes; frame margins come from the approved A4."""
from dataclasses import dataclass
from drawing_frame import W,H,PAGE,DRAWING

@dataclass(frozen=True)
class Format:
    name: str
    width: int
    height: int
    countersign_top_svg: float
    cross_y_svg: tuple[float,float]

    @property
    def prefix(self):
        return self.name+"_Landscape"

    def expand(self,rect):
        l,t,r,b=rect
        return l,t,round(r+self.width-W,3),round(b+self.height-H,3)

    @property
    def inner_svg(self):
        return self.expand(DRAWING)

    @property
    def outer_svg(self):
        return self.expand(PAGE)

    @property
    def bottom_margin(self):
        return round(self.height-self.inner_svg[3],3)

    @property
    def basis(self):
        return "Approved A4 frame and fixed title block; left strip reflowed for this sheet"

FORMATS={
    "A1": Format("A1",841,594,255.0,(136.7,434.5)),
    "A2": Format("A2",594,420,168.0,(101.1,301.8)),
    "A3": Format("A3",420,297,89.0,(61.2,200.6)),
}
