"""Rule out a published mass only when the independently proven intervals are disjoint."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum


class MassCheck(str, Enum):
    CONFLICT = "conflict"
    COMPATIBLE = "compatible"


def _positive(value: str | int | Decimal) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError) as err:
        raise ValueError("a positive decimal value is required") from err
    if not out.is_finite() or out <= 0:
        raise ValueError("a positive finite decimal value is required")
    return out


@dataclass(frozen=True, slots=True)
class MassInterval:
    """Positive kilograms. A missing bound remains unknown, not an inferred estimate."""
    lower_kg: Decimal | None = None
    upper_kg: Decimal | None = None

    def __post_init__(self) -> None:
        for key in ("lower_kg", "upper_kg"):
            if (value := getattr(self, key)) is not None:
                object.__setattr__(self, key, _positive(value))
        if self.lower_kg is None and self.upper_kg is None:
            raise ValueError("at least one provenance-backed bound is required")
        if self.lower_kg is not None and self.upper_kg is not None and self.lower_kg > self.upper_kg:
            raise ValueError("reversed bounds")


def compare_single_piece_mass(
    computed: MassInterval,
    printed_kg: str,
    *,
    rounding_step_kg: str,
) -> MassCheck:
    """Compare same material and fabrication state only; overlap is not model approval."""
    mass, step = map(_positive, (printed_kg, rounding_step_kg))
    half = step / 2
    if computed.lower_kg is not None and computed.lower_kg > mass + half:
        return MassCheck.CONFLICT
    if computed.upper_kg is not None and computed.upper_kg < mass - half:
        return MassCheck.CONFLICT
    return MassCheck.COMPATIBLE
