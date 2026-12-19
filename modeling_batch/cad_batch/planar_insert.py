"""Normalize explicitly selected, positive uniform XY block transforms.

This is a coordinate adapter, not a view selector or a drawing-unit detector.
See Autodesk DXF INSERT and OCS documentation. The adapter accepts radians;
readers of textual DXF must convert its angle fields before calling it.
"""
from __future__ import annotations

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass

Point = tuple[float, float]


def _point(value: Sequence[float]) -> complex:
    if len(value) not in (2, 3) or not all(map(math.isfinite, value)):
        raise ValueError("expected a finite XY point")
    if len(value) == 3 and value[2] != 0:
        raise ValueError("nonzero elevation is unsupported")
    return complex(value[0], value[1])


@dataclass(frozen=True, slots=True)
class PlanarInsert:
    factor: complex = 1 + 0j
    offset: complex = 0j

    def __post_init__(self) -> None:
        if not (cmath.isfinite(self.factor) and self.factor and cmath.isfinite(self.offset)):
            raise ValueError("invalid planar similarity")

    @classmethod
    def from_insert(
        cls, *, insertion: Sequence[float], base: Sequence[float],
        scales: Sequence[float] = (1., 1., 1.), rotation: float = 0.,
        normal: Sequence[float] = (0., 0., 1.),
        rows: int = 1, columns: int = 1,
    ) -> PlanarInsert:
        if tuple(normal) != (0., 0., 1.) or rows != 1 or columns != 1:
            raise ValueError("tilted, inverted or array INSERT requires a separate adapter")
        if len(scales) != 3 or not all(math.isfinite(s) and s > 0 for s in scales):
            raise ValueError("invalid, mirrored or collapsed INSERT scale")
        if scales[0] != scales[1] or not math.isfinite(rotation):
            raise ValueError("non-uniform XY scale or invalid angle")
        f = cmath.rect(scales[0], rotation)
        return cls(f, _point(insertion) - f * _point(base))

    def point(self, point: Sequence[float]) -> Point:
        z = self.factor * _point(point) + self.offset
        if not cmath.isfinite(z):
            raise ValueError("transformed point overflow")
        return z.real, z.imag

    def length(self, length: float) -> float:
        output = abs(self.factor) * length
        if length < 0 or not math.isfinite(output):
            raise ValueError("invalid transformed length")
        return output

    def arc_angles(self, start: float, end: float) -> tuple[float, float]:
        """Rotate an unwrapped directed angle pair without losing its sweep."""
        if not (math.isfinite(start) and math.isfinite(end)):
            raise ValueError("invalid arc angles")
        angle = cmath.phase(self.factor)
        return start + angle, end + angle

    def compose(self, inner: PlanarInsert) -> PlanarInsert:
        """Return self(inner(p)); outer block after its nested block."""
        return PlanarInsert(self.factor * inner.factor, self.factor * inner.offset + self.offset)
