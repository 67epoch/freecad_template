"""Cross-check explicitly identified hole occurrences against a drawing callout."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from collections.abc import Iterable


@dataclass(frozen=True, slots=True, kw_only=True)
class HoleOccurrence:
    """A unique physical feature, after view and block registration."""
    key: str
    diameter_mm: float


@dataclass(frozen=True, slots=True)
class HoleDisagreement:
    count_delta: int
    wrong_diameters: tuple[HoleOccurrence, ...]

    @property
    def matches(self) -> bool:
        return self.count_delta == 0 and not self.wrong_diameters


def check_hole_callout(
    *, nominal_mm: float, expected_count: int, occurrences: Iterable[HoleOccurrence],
    measurement_tol_mm: float = 1e-5,
) -> HoleDisagreement:
    """Compare without silently rounding, deduplicating, or changing feature scope.

    measurement_tol_mm is an extraction precision, not a manufacturing tolerance.
    This gate does not choose which drawn cylinders are the same physical feature.
    """
    if (not isfinite(nominal_mm) or nominal_mm <= 0 or type(expected_count) is not int
            or expected_count < 1 or not isfinite(measurement_tol_mm) or measurement_tol_mm < 0):
        raise ValueError("positive diameter/count and finite nonnegative measurement tolerance required")
    features = tuple(occurrences)
    keys = [o.key for o in features]
    if (any(not k or k.strip() != k for k in keys) or len(set(keys)) != len(keys)
            or any(not isfinite(o.diameter_mm) or o.diameter_mm <= 0 for o in features)):
        raise ValueError("unique sourced occurrence keys and positive finite diameters required")
    wrong = tuple(sorted((o for o in features if abs(o.diameter_mm-nominal_mm) > measurement_tol_mm),
                         key=lambda o: o.key))
    return HoleDisagreement(len(features)-expected_count, wrong)
