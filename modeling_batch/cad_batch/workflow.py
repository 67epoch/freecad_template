"""Stable classify -> prepare -> build API for thin FreeCAD macros."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Literal

from math import isfinite

from .modeling import Figure, Sheet, Source, make_model, validate_figure
from .parallel_returns import (DevelopmentProof, ParallelReturns, ParallelReturnRecipe,
                               build_parallel_returns)

type CutStage = Literal["none", "flat", "after_form", "unknown"]


class Family(str, Enum):
    FLAT_BLANK = "sheet.flat.blank.v1"
    FLAT_CUT = "sheet.flat.cut.v1"
    FOLDED = "sheet.folded"
    PARALLEL_RETURNS = "sheet.folded.parallel_returns.v1"
    FORMED = "sheet.formed"
    WELDMENT = "weldment"
    PURCHASED = "purchased"
    UNCLASSIFIED = "unclassified"
    OTHER = "other"


@dataclass(frozen=True, slots=True, kw_only=True)
class Facts:
    category: Literal["sheet", "weldment", "purchased", "other"]
    thickness_mm: float | None = None
    bend_count: int | None = None
    cut_stage: CutStage = "unknown"
    three_dimensional_form: bool | None = None
    fold_family: Literal["parallel_returns"] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Request:
    source: Source
    facts: Facts
    figure: Figure | None = None
    parallel_spec: ParallelReturns | None = None
    development_proof: DevelopmentProof | None = None
    reference_blank: Figure | None = None


@dataclass(frozen=True, slots=True)
class Decision:
    family: Family
    reason: str


@dataclass(frozen=True, slots=True)
class Ready:
    family: Family
    recipe: Sheet | ParallelReturnRecipe


@dataclass(frozen=True, slots=True)
class Hold:
    family: Family
    reason: str


type Preparation = Ready | Hold


def classify(facts: Facts) -> Decision:
    match facts:
        case Facts(category="weldment"):
            return Decision(Family.WELDMENT, "use BOM and assembly references")
        case Facts(category="purchased"):
            return Decision(Family.PURCHASED, "use controlled vendor or standard model")
        case Facts(category="other"):
            return Decision(Family.OTHER, "not a sheet-metal process")
        case Facts(category="sheet", three_dimensional_form=True):
            return Decision(Family.FORMED, "formed feature requires separate process evidence")
        case Facts(category="sheet", three_dimensional_form=False, bend_count=2,
                   fold_family="parallel_returns", cut_stage="none" | "flat"):
            return Decision(Family.PARALLEL_RETURNS, "explicit parallel returns on a developed blank")
        case Facts(category="sheet", three_dimensional_form=False, bend_count=n) if n is not None and n > 0:
            return Decision(Family.FOLDED, "drawing confirms bends")
        case Facts(category="sheet", three_dimensional_form=False, bend_count=0, cut_stage="none"):
            return Decision(Family.FLAT_BLANK, "outer cut only")
        case Facts(category="sheet", three_dimensional_form=False, bend_count=0, cut_stage="flat"):
            return Decision(Family.FLAT_CUT, "internal cuts on flat stock")
        case _:
            return Decision(Family.UNCLASSIFIED, "missing or inconsistent forming/cut evidence")


def _flat(request: Request, family: Family) -> Preparation:
    t, f = request.facts.thickness_mm, request.figure
    if t is None or not isfinite(t) or t <= 0 or f is None:
        return Hold(family, "controlled thickness and full contour are required")
    if bool(f.cutouts or f.holes) != (family is Family.FLAT_CUT):
        return Hold(family, "inner feature geometry conflicts with cut classification")
    try:
        validate_figure(f)
    except ValueError as error:
        return Hold(family, str(error))
    return Ready(family, Sheet(request.source, t, f))


def _parallel(request: Request, family: Family) -> Preparation:
    spec, figure, proof, reference = (request.parallel_spec, request.figure,
                                      request.development_proof, request.reference_blank)
    if spec is None or proof is None or figure is None or reference is None:
        return Hold(family, "explicit bend geometry and independently extracted flat profile required")
    try:
        spec.k_ansi()
        if request.facts.thickness_mm != spec.thickness_mm:
            raise ValueError("source thickness and bend recipe disagree")
        if not (isfinite(proof.area_mm2) and isfinite(proof.perimeter_mm)
                and proof.area_mm2 > 0 and proof.perimeter_mm > 0):
            raise ValueError("invalid source development measurements")
        counts = [len(f.holes) + len(f.cutouts) for f in (figure, reference)]
        if counts != [proof.closed_loops - 1] * 2 or bool(counts[0]) != (request.facts.cut_stage == "flat"):
            raise ValueError("source loops and prior cut stage disagree")
        for f in (figure, reference):
            validate_figure(f)
    except ValueError as error:
        return Hold(family, str(error))
    return Ready(family, ParallelReturnRecipe(source=request.source, blank=figure, spec=spec,
                                              proof=proof, reference_blank=reference))


_BUILDERS = {Family.FLAT_BLANK: _flat, Family.FLAT_CUT: _flat,
             Family.PARALLEL_RETURNS: _parallel}


def prepare(request: Request) -> Preparation:
    choice = classify(request.facts)
    if not all(v.strip() for v in (request.source.drawing_code, request.source.revision,
                                   request.source.provenance, request.source.material)):
        return Hold(choice.family, "drawing code, revision, provenance and material are required")
    builder = _BUILDERS.get(choice.family)
    if builder is None:
        return Hold(choice.family, choice.reason + "; no approved builder registered")
    return builder(request, choice.family)


def build(request: Request, output: Path) -> float:
    match prepare(request):
        case Ready(_, ParallelReturnRecipe() as recipe):
            return build_parallel_returns(recipe, output)
        case Ready(_, recipe):
            return make_model(recipe, output)
        case Hold(family, reason):
            raise ValueError(f"{family.value}: {reason}")

