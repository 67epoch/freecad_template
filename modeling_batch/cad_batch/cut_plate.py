"""Native machined/cut plate for materials that must not enter sheet-metal folds."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from .modeling import Figure, Source, _closed, _imports, _sketch


@dataclass(frozen=True, slots=True)
class CutPlate:
    source: Source
    thickness_mm: float
    figure: Figure


def make_cut_plate(recipe: CutPlate, output: Path) -> float:
    output=Path(output)
    if output.suffix!=".FCStd" or output.exists():
        raise ValueError("use a new FCStd output path")
    if not isfinite(recipe.thickness_mm) or recipe.thickness_mm<=0:
        raise ValueError("controlled positive sheet thickness is required")
    if not all(v.strip() for v in (recipe.source.drawing_code,recipe.source.revision,recipe.source.provenance,recipe.source.material)):
        raise ValueError("controlled identity and material are required")
    A,_=_imports()
    doc=A.newDocument("CutPlate")
    try:
        body=doc.addObject("PartDesign::Body","Body");body.Label=recipe.source.drawing_code
        for k,v in zip(("DrawingCode","Revision","Provenance","Material","Notes"),
                       (recipe.source.drawing_code,recipe.source.revision,recipe.source.provenance,recipe.source.material,recipe.source.notes),strict=True):
            body.addProperty("App::PropertyString",k,"Drawing");setattr(body,k,v)
        sketch=_sketch(body,"CutProfile",recipe.figure);doc.recompute()
        pad=body.newObject("PartDesign::Pad","PlateThickness")
        pad.Profile=sketch;pad.Length=recipe.thickness_mm;pad.Refine=True
        doc.recompute();sketch.Visibility=False
        volume=_closed(body).Volume
        doc.saveAs(str(output))
        return volume
    finally:
        A.closeDocument(doc.Name)
