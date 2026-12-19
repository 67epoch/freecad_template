"""Rebuild the opposite hand of a source-authorized planar sheet recipe."""
from dataclasses import replace
from math import isfinite

from .modeling import Arc, Circle, Figure, Line, validate_figure
from .native_fold import FoldLine


def reflect_blank_x(
    blank: Figure, bends: tuple[FoldLine, ...], *, axis_x_mm: float, basis: str,
) -> tuple[Figure, tuple[FoldLine, ...]]:
    """Reflect across x=axis in the developed plane; keep axial folds and stock.

    This transforms recipe data, not a completed mesh or a second pattern
    solid. It does not infer handedness from matching sizes or filenames.
    Fold support segments exchange endpoints to preserve which side of their
    oriented line moves and keep the sign of physical out-of-plane displacement.
    """
    if not isfinite(axis_x_mm) or not basis.strip():
        raise ValueError("finite mirror datum and documented handed-pair authority required")
    validate_figure(blank)
    def point(p):
        return (2*axis_x_mm-p[0],p[1])
    def loop(segments):
        # Restore directed loop winding after applying an improper transform.
        return tuple(
            Line(point(e.end),point(e.start)) if isinstance(e,Line)
            else Arc(point(e.end),point(e.middle),point(e.start))
            for e in reversed(segments))
    reflected=Figure(loop(blank.outer),tuple(loop(q) for q in blank.cutouts),
                     tuple(Circle(point(c.center),c.radius) for c in blank.holes))
    reflected_bends=tuple(replace(f, ends=(point(f.ends[1]),point(f.ends[0])),
                                  basis=f"{f.basis}; handed authority: {basis}") for f in bends)
    validate_figure(reflected)
    return reflected,reflected_bends
