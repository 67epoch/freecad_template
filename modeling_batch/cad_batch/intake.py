"""Exact delivery-name preflight; list the actual destination, not Drive search."""
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum


class Intake(str, Enum):
    NEW = "new"
    COMPLETE = "complete"
    PARTIAL = "partial"
    HOLD = "hold"


@dataclass(frozen=True, slots=True)
class Existing:
    state: Intake
    names: tuple[str, ...]


def decide_delivery(code: str, names: Iterable[str], *,
                    quarantine_prefix: str = "【待核勿用】") -> Existing:
    if not code or code != code.strip() or any(c in code for c in "/\\"):
        raise ValueError("expected an exact drawing code, not a path")
    expected={f"{code}.FCStd",f"{code}.FCMacro",f"{code}_轴测.png"}
    present=[]; quarantined=[]
    for n in names:
        if n in expected:
            present.append(n)
        elif n.startswith(quarantine_prefix) and n.removeprefix(quarantine_prefix) in expected:
            quarantined.append(n)
    if quarantined or len(present)!=len(set(present)):
        return Existing(Intake.HOLD,tuple(sorted(present+quarantined)))
    if not present:
        return Existing(Intake.NEW,())
    return Existing(Intake.COMPLETE if set(present)==expected else Intake.PARTIAL,tuple(sorted(present)))
