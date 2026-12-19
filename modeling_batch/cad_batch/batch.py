"""Build a prepared batch in one FreeCAD session; no private data is embedded here."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Iterable
from .modeling import Recipe, make_model

@dataclass(frozen=True, slots=True)
class Job:
    recipe: Recipe
    output: Path

@dataclass(frozen=True, slots=True)
class Result:
    drawing: str
    seconds: float
    volume_mm3: float | None
    failure: str | None

def run_batch(jobs: Iterable[Job]) -> tuple[Result, ...]:
    jobs=tuple(jobs)
    keys=[(j.recipe.source.drawing_code,j.recipe.source.revision) for j in jobs]
    if len(keys)!=len(set(keys)):
        raise ValueError("duplicate drawing/revision in batch")
    if len({j.output.resolve() for j in jobs})!=len(jobs):
        raise ValueError("duplicate output path in batch")
    results=[]
    for job in jobs:
        start=perf_counter()
        try:
            v=make_model(job.recipe,job.output)
        except Exception as ex:
            results.append(Result(job.recipe.source.drawing_code,perf_counter()-start,None,str(ex)))
        else:
            results.append(Result(job.recipe.source.drawing_code,perf_counter()-start,v,None))
    return tuple(results)
