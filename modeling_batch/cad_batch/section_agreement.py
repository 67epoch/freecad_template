"""Non-mutating comparison of nominal thickness/radius and true normal sections."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True, slots=True, kw_only=True)
class SectionEvidence:
    source: str
    wall_mm: float
    inside_radius_mm: float | None = None
    outside_radius_mm: float | None = None

def verify_section_agreement(*, thickness_mm: float, radius_mm: float | None,
                             observations: tuple[SectionEvidence, ...],
                             numeric_tol_mm: float = 1e-4) -> tuple[str, ...]:
    """The caller identifies the same wall and concentric arcs, not nearby circles."""
    def positive(x):
        return type(x) in (float, int) and isfinite(x) and x > 0
    if not (positive(thickness_mm) and positive(numeric_tol_mm) and numeric_tol_mm <= .01
            and (radius_mm is None or positive(radius_mm))):
        raise ValueError("invalid nominal or CAD numerical tolerance")
    if not observations:
        return ("no true-section evidence",)
    names, issues = set(), []
    for x in observations:
        name = x.source.strip()
        if not name or name in names:
            issues.append("unidentified or duplicate section")
            continue
        names.add(name)
        if not positive(x.wall_mm):
            issues.append(f"{name}: invalid normal wall measurement")
            continue
        if abs(thickness_mm - x.wall_mm) > numeric_tol_mm:
            issues.append(f"{name}: straight wall differs from nominal thickness")
        a,b = x.inside_radius_mm,x.outside_radius_mm
        if radius_mm is None:
            if a is not None or b is not None:
                issues.append(f"{name}: unexpected bend on nominal flat wall")
        elif not positive(a) or not positive(b) or b <= a:
            issues.append(f"{name}: no verified concentric bend-radius pair")
        else:
            if abs(a-radius_mm) > numeric_tol_mm:
                issues.append(f"{name}: inside radius differs from nominal")
            if abs((b-a)-x.wall_mm) > numeric_tol_mm:
                issues.append(f"{name}: radius difference does not match straight wall")
    return tuple(issues)
