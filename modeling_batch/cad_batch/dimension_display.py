"""Recognize verified decimal formatting, never manual engineering overrides."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext

@dataclass(frozen=True, slots=True, kw_only=True)
class DisplayEvidence:
    measurement: Decimal
    printed_value: Decimal
    decimals: int
    automatic_placeholder: bool
    rounding_increment_mm: Decimal
    linear_factor: Decimal

def matches_display(evidence: DisplayEvidence) -> bool:
    values = (evidence.measurement, evidence.printed_value, evidence.rounding_increment_mm, evidence.linear_factor)
    if (not all(isinstance(v, Decimal) and v.is_finite() for v in values)
            or evidence.automatic_placeholder is not True or type(evidence.decimals) is not int
            or not 0 <= evidence.decimals <= 9 or evidence.rounding_increment_mm != 0
            or evidence.linear_factor != 1 or not 0 < evidence.measurement <= 10**9
            or not 0 <= evidence.printed_value <= 10**9):
        return False
    with localcontext() as c:
        c.prec = 32
        return evidence.measurement.quantize(Decimal(1).scaleb(-evidence.decimals),
                                             rounding=ROUND_HALF_UP) == evidence.printed_value
