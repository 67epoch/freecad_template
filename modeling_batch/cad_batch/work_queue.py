"""Deterministic intake queues; classify before opening FreeCAD or writing output."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from .dimension_evidence import Evidence, Requirement, verify_dimensions
from .hole_evidence import ScopedHoleCallout, verify_scoped_holes
from .intake import Intake, decide_delivery
from .workflow import Hold, Ready, Request, classify, prepare


class Lane(str, Enum):
    READY = "ready_for_native_build"
    REVIEW = "review_required"
    EXISTING = "existing_complete"


@dataclass(frozen=True, slots=True, kw_only=True)
class Candidate:
    archive_group: str
    archive_code: str
    request: Request
    geometry_evidence: tuple[str, ...] = ()
    dimension_requirements: tuple[Requirement, ...] = ()
    dimension_proof: tuple[Evidence, ...] = ()
    hole_checks: tuple[ScopedHoleCallout, ...] = ()
    blockers: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Routed:
    candidate: Candidate
    lane: Lane
    family: str
    reasons: tuple[str, ...]
    prepared: Ready | None


def route_candidates(
    candidates: Iterable[Candidate], *, listed_names: Mapping[str, Iterable[str]],
) -> tuple[Routed, ...]:
    """Isolate individual errors, refuse duplicates, group healthy jobs by family.

    Each destination must have an explicit, complete, authoritative listing.
    Unlisted destinations are not assumed empty. Queueing is not a release;
    even a READY row must pass its CAD checks and receive a remote receipt.
    """
    rows=tuple(candidates)
    copies=Counter((x.archive_group,x.archive_code) for x in rows)
    deliveries={k:tuple(v) for k,v in listed_names.items()}
    queue=[]
    for c in sorted(rows,key=lambda x:(x.archive_group,x.archive_code,x.request.source.revision)):
        family=classify(c.request.facts).family.value
        if copies[c.archive_group,c.archive_code]>1:
            queue.append(Routed(c,Lane.REVIEW,family,("duplicate candidate/competing revision",),None))
            continue
        if not c.archive_group or c.archive_group not in deliveries:
            queue.append(Routed(c,Lane.REVIEW,family,("authoritative directory listing absent",),None))
            continue
        try:
            existing=decide_delivery(c.archive_code,deliveries[c.archive_group])
        except ValueError as error:
            queue.append(Routed(c,Lane.REVIEW,family,(str(error),),None))
            continue
        if existing.state is Intake.COMPLETE:
            queue.append(Routed(c,Lane.EXISTING,family,("existing complete triplet",),None))
            continue
        if existing.state is not Intake.NEW:
            queue.append(Routed(c,Lane.REVIEW,family,("partial/quarantined/duplicate archive",),None))
            continue
        if c.blockers or not any(x.strip() for x in c.geometry_evidence):
            queue.append(Routed(c,Lane.REVIEW,family,c.blockers or ("geometry evidence missing",),None))
            continue
        if c.dimension_requirements or c.dimension_proof:
            req=c.dimension_requirements
            if any((x.drawing_code,x.revision) !=
                   (c.request.source.drawing_code,c.request.source.revision) for x in req):
                dimension_holds=("dimension bindings do not match the recipe drawing revision",)
            else:
                dimension_holds=verify_dimensions(req,c.dimension_proof)
            if dimension_holds:
                queue.append(Routed(c,Lane.REVIEW,family,dimension_holds,None))
                continue
        hole_holds = []
        for check in c.hole_checks:
            if (check.drawing_code, check.revision) != (
                c.request.source.drawing_code, c.request.source.revision,
            ):
                hole_holds.append("hole callout does not match the recipe drawing revision")
                continue
            try:
                hole_holds.extend(verify_scoped_holes(check))
            except ValueError as error:
                hole_holds.append(f"invalid hole evidence: {error}")
        if hole_holds:
            queue.append(Routed(c,Lane.REVIEW,family,tuple(hole_holds),None))
            continue
        use=prepare(c.request)
        if isinstance(use,Hold):
            queue.append(Routed(c,Lane.REVIEW,family,(use.reason,),None))
        else:
            queue.append(Routed(c,Lane.READY,family,c.warnings,use))
    order={Lane.READY:0,Lane.REVIEW:1,Lane.EXISTING:2}
    return tuple(sorted(queue,key=lambda x:(order[x.lane],x.family,x.candidate.archive_group,x.candidate.archive_code)))
