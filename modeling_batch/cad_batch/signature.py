"""Observable native-geometry signature for same-version rebuild regression.

Not a proof of geometric equivalence or a replacement for drawing inspection.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
from json import dumps
from math import isfinite


@dataclass(frozen=True, slots=True)
class Signature:
    solids: int
    volume_mm3: float
    bounds_mm: tuple[float, ...]
    points_mm: tuple[tuple[float, ...], ...]
    edges: tuple[tuple, ...]
    faces: tuple[tuple, ...]

    def digest(self) -> str:
        return sha256(dumps(asdict(self), sort_keys=True, allow_nan=False,
                            separators=(",", ":")).encode("utf-8")).hexdigest()


def capture(shape, *, decimals: int = 6) -> Signature:
    if not 3 <= decimals <= 9:
        raise ValueError("signature precision outside supported range")
    if shape.isNull() or not shape.isValid() or not shape.isClosed() or len(shape.Solids)!=1:
        raise ValueError("expected one valid closed native solid")

    def q(n):
        if not isfinite(n):
            raise ValueError("nonfinite CAD measurement")
        return round(n,decimals) or 0.0

    def xyz(v):
        return tuple(map(q,(v.x,v.y,v.z)))

    def vertices(obj):
        return tuple(sorted(xyz(v.Point) for v in obj.Vertexes))

    def descriptor(g):
        name = type(g).__name__
        return (name, q(g.Radius) if hasattr(g,"Radius") else None,
                xyz(g.Center) if hasattr(g,"Center") else ())

    def canon(rows):
        return tuple(sorted(rows,key=lambda r:dumps(r,separators=(",",":"))))

    b=shape.optimalBoundingBox(False,False)
    edges=canon((descriptor(e.Curve),q(e.Length),xyz(e.CenterOfMass),vertices(e))
                for e in shape.Edges)
    faces=canon((descriptor(f.Surface),q(f.Area),xyz(f.CenterOfMass),vertices(f),len(f.Wires))
                for f in shape.Faces)
    return Signature(len(shape.Solids),q(shape.Volume),
                     tuple(map(q,(b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax))),
                     vertices(shape),edges,faces)
