"""Non-mutating diagnosis for a Fold Wall slice that does not partition stock."""
from dataclasses import dataclass
from math import isfinite
from typing import Literal

CutStatus = Literal["partitioned", "corner_bridge", "disconnected_support", "no_partition"]


@dataclass(frozen=True, slots=True, kw_only=True)
class BendSliceReport:
    nominal_pieces: int
    deep_probe_pieces: int
    support_edges: int
    section_depth_mm: float
    thickness_mm: float

    @property
    def status(self) -> CutStatus:
        values = (self.section_depth_mm, self.thickness_mm)
        if not all(map(isfinite, values)) or self.thickness_mm <= 0 or self.section_depth_mm < 0:
            raise ValueError("positive finite sheet thickness and finite section depth required")
        for count in (self.nominal_pieces, self.deep_probe_pieces, self.support_edges):
            if type(count) is not int or count < 0:
                raise ValueError("counts must be non-negative integers")
        if self.support_edges != 1:
            return "disconnected_support"
        if self.nominal_pieces == 2:
            return "partitioned"
        if (self.nominal_pieces == 1 and self.deep_probe_pieces == 2
                and self.section_depth_mm > self.thickness_mm + 1e-5):
            return "corner_bridge"
        return "no_partition"


def audit_bend_slice(shape, support_face, axis_edge, thickness_mm: float) -> BendSliceReport:
    """Read a modeled axis and its support face; do not change thickness or geometry.

    The deep slice is a local diagnostic topology test only. Its result is not a
    modified fold, proof of manufacturability, or authorization to change a relief.
    """
    import BOPTools.SplitAPI
    import Part

    if (not isfinite(thickness_mm) or thickness_mm <= 0
            or not shape.isValid() or len(shape.Solids) != 1
            or not isinstance(support_face.Surface, Part.Plane)
            or not isinstance(axis_edge.Curve, Part.Line) or axis_edge.Length <= 1e-6):
        raise ValueError("one valid solid, planar support, straight axis and positive thickness required")
    normal = support_face.normalAt(0, 0)
    offset = max(abs((v.Point-support_face.CenterOfMass).dot(normal)) for v in axis_edge.Vertexes)
    if offset > 1e-5:
        raise ValueError("axis must lie in the support plane")
    support = support_face.common(axis_edge)
    # Intersect a full, centered plane normal to the selected sheet skin.
    reach = shape.BoundBox.DiagonalLength + thickness_mm
    profile = axis_edge.copy()
    profile.translate(normal * reach)
    section = shape.common(profile.extrude(-2 * reach * normal))
    loc = support_face.CenterOfMass
    ds = [(v.Point-loc).dot(normal) for v in section.Vertexes]
    def pieces(depth: float) -> int:
        surface = axis_edge.extrude(-depth * normal)
        cut = BOPTools.SplitAPI.slice(shape, surface.Faces, "Standard", 0.0)
        return len(cut.Solids)
    return BendSliceReport(nominal_pieces=pieces(thickness_mm),
                           deep_probe_pieces=pieces(2 * thickness_mm),
                           support_edges=len(support.Edges),
                           section_depth_mm=max(ds, default=0.)-min(ds,default=0.),
                           thickness_mm=thickness_mm)
