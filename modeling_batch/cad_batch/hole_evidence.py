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


@dataclass(frozen=True, slots=True, kw_only=True)
class HoleView:
    """Explicit registration of physical occurrence keys in one source view."""
    view: str
    keys_in_scope: tuple[str, ...]
    occurrences: tuple[HoleOccurrence, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ScopedHoleCallout:
    drawing_code: str
    revision: str
    feature: str
    nominal_mm: float
    expected_count: int
    occurrence_keys: tuple[str, ...]
    views: tuple[HoleView, ...]


def verify_scoped_holes(
    callout: ScopedHoleCallout, *, measurement_tol_mm: float = 1e-5,
) -> tuple[str, ...]:
    """Cross-check a full registered view and any supplied details independently.

    Keys must be assigned by registration from the source, not by measured
    diameter. A detail can corroborate or contradict its subset but cannot
    substitute for a full view. Measurements from different views never add up.
    """
    def keys(items: Iterable[str]) -> set[str]:
        values = tuple(items)
        if (not values or any(not x or x.strip() != x for x in values)
                or len(set(values)) != len(values)):
            raise ValueError("nonempty unique scoped keys required")
        return set(values)

    universe = keys(callout.occurrence_keys)
    if type(callout.expected_count) is not int or callout.expected_count < 1:
        raise ValueError("positive expected count required")
    if len(universe) != callout.expected_count:
        raise ValueError("registered keys do not account for the original callout count")
    if (not isfinite(callout.nominal_mm) or callout.nominal_mm <= 0
            or not isfinite(measurement_tol_mm) or measurement_tol_mm < 0):
        raise ValueError("invalid diameter or measurement precision")
    if callout.views:
        keys(v.view for v in callout.views)
    full = False
    issues: list[str] = []
    tag = callout.feature
    if not tag.strip():
        raise ValueError("hole feature name required")
    for view in sorted(callout.views, key=lambda v: v.view):
        scope = keys(view.keys_in_scope)
        if not scope <= universe:
            raise ValueError(f"{tag}/{view.view}: coverage outside callout scope")
        full |= scope == universe
        by_key = {o.key: o for o in view.occurrences}
        result = check_hole_callout(nominal_mm=callout.nominal_mm, expected_count=len(scope),
                                   occurrences=view.occurrences, measurement_tol_mm=measurement_tol_mm)
        prefix = f"{tag}/{view.view}"
        for key in sorted(scope - by_key.keys()):
            issues.append(f"{prefix}/{key}: missing occurrence")
        for key in sorted(by_key.keys() - scope):
            issues.append(f"{prefix}/{key}: unexpected occurrence")
        for o in result.wrong_diameters:
            issues.append(f"{prefix}/{o.key}: observed diameter {o.diameter_mm:.8g} mm, "
                          f"callout {callout.nominal_mm:.8g} mm")
    if not full:
        issues.append(f"{tag}: no full registered source view")
    return tuple(issues)
