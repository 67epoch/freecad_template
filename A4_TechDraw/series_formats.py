"""Nominal sheet sizes and frame positions for A0–A3, in millimetres."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Format:
    name: str
    width: int
    height: int
    clearance: float
    countersign_top_svg: float
    cross_y_svg: tuple[float,float]
    basis: str

    @property
    def prefix(self):
        return self.name+"_Landscape"

    @property
    def inner_svg(self):
        return (25.5,self.clearance,self.width-self.clearance,self.height-self.clearance)

# Values from the product sheets are normalized to the nominal paper size.
# A0 uses the A1-family project conventions, not the unrelated third-party title block.
FORMATS={
    "A0": Format("A0",1189,841,10.5,378.5,(201.0,634.0),"A1-family layout adapted to nominal A0"),
    "A1": Format("A1",841,594,10.5,255.0,(136.7,434.5),"4303 PM180 and 4304.5400"),
    "A2": Format("A2",594,420,10.5,168.0,(101.1,301.8),"4302 PM120"),
    "A3": Format("A3",420,297,5.5,89.0,(61.2,200.6),"4302.5000.03"),
}
