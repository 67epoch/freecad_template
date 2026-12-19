"""Convert exact, editable native sources to self-contained A2plus instances."""

from dataclasses import dataclass
from hashlib import file_digest
from math import isclose, isfinite
from pathlib import Path

from cad_batch.assembly_sources import SourceIdentity, checked_source


@dataclass(frozen=True, slots=True, kw_only=True)
class LocalPlacement:
    x_axis: tuple[float, float, float]
    y_axis: tuple[float, float, float]
    origin: tuple[float, float, float]

    def __post_init__(self):
        vectors = (self.x_axis, self.y_axis, self.origin)
        if any(len(v) != 3 or not all(isfinite(n) for n in v) for v in vectors):
            raise ValueError("finite three-dimensional axes and origin required")
        def dot(a, b):
            return sum(x*y for x, y in zip(a, b, strict=True))
        if not (
            isclose(dot(self.x_axis, self.x_axis), 1., rel_tol=0., abs_tol=1e-9)
            and isclose(dot(self.y_axis, self.y_axis), 1., rel_tol=0., abs_tol=1e-9)
            and isclose(dot(self.x_axis, self.y_axis), 0., rel_tol=0., abs_tol=1e-9)
        ):
            raise ValueError("placement axes must be orthonormal; no scaling or skew")


@dataclass(frozen=True, slots=True, kw_only=True)
class LocalOccurrence:
    identity: SourceIdentity
    object_name: str
    occurrence: str
    placement: LocalPlacement


def _closed(shape):
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1 or not shape.isClosed():
        raise ValueError("each local occurrence requires exactly one valid closed solid")
    return shape


def _same(a, b):
    _closed(a)
    _closed(b)
    if abs(a.Volume - b.Volume) > .002 or a.cut(b).Volume + b.cut(a).Volume > .002:
        raise ValueError("source and assembly B-rep disagree")


def _stamp(obj, field, value):
    setattr(obj.addProperty("App::PropertyString", field, "Assembly Evidence"), field, value)
    obj.setEditorMode(field, 1)


def add_local_occurrence(doc, root: Path, spec: LocalOccurrence):
    """Copy the named formed Body, then use A2plus's local-part conversion.

    Call only on a new staged assembly, with Addon Manager's A2plus available
    in its GUI process. This never saves or changes the original source.
    """
    import FreeCAD as app
    from a2p_convertPart import convertToImportedPart

    if not spec.occurrence.strip() or not spec.object_name.isidentifier():
        raise ValueError("an explicit native object and occurrence identifier are required")
    if any(getattr(o, "OccurrenceId", None) == spec.occurrence for o in doc.Objects):
        raise ValueError("duplicate occurrence")
    source = checked_source(Path(doc.FileName), root, spec.identity)
    if any(d.FileName and Path(d.FileName).resolve() == source for d in app.listDocuments().values()):
        raise ValueError("close existing source instances before performing an exact-byte import")
    child = app.openDocument(str(source))
    try:
        original = child.getObject(spec.object_name)
        if original is None or not original.isDerivedFrom("PartDesign::Body"):
            raise ValueError("the declared formed Body does not exist")
        if any(o.Document.Name != child.Name for o in original.OutListRecursive):
            raise ValueError("unverified external dependency in source")
        before = _closed(original.Shape).copy()
        copied = doc.copyObject(original, True)
    finally:
        app.closeDocument(child.Name)
    app.setActiveDocument(doc.Name)
    _same(before, copied.Shape)
    copied.Label = "Embedded native source " + spec.occurrence
    _stamp(copied, "SourceFileDigest", spec.identity.sha256)
    _stamp(copied, "SourceFileName", source.name)
    _stamp(copied, "SourceBodyName", spec.object_name)
    copied.ViewObject.show()
    seen = {o.Name for o in doc.Objects}
    convertToImportedPart(doc, copied)
    matches = [o for o in doc.Objects if o.Name not in seen and
               getattr(o, "localSourceObject", None) == copied.Name]
    if len(matches) != 1:
        raise ValueError("A2plus did not create exactly one local occurrence")
    part = matches[0]
    _same(before, part.Shape)
    v = app.Vector
    x, y = v(*spec.placement.x_axis), v(*spec.placement.y_axis)
    pose = app.Placement(v(*spec.placement.origin), app.Rotation(x, y, x.cross(y), "ZXY"))
    before.Placement = pose.multiply(before.Placement)
    part.Placement = pose.multiply(part.Placement)
    part.fixedPosition = True
    _stamp(part, "OccurrenceId", spec.occurrence)
    doc.recompute()
    copied.ViewObject.hide()
    part.ViewObject.show()
    _same(before, part.Shape)
    with source.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != spec.identity.sha256:
            raise ValueError("source changed during local conversion")
    return part.Name, copied.Name, before


def audit_local_occurrence(doc, part_name, source_name, expected, *, test_update=False):
    """Audit visible local conversion after first reopen; update only if requested."""
    part, source = doc.getObject(part_name), doc.getObject(source_name)
    if part is None or source is None or part.sourceFile != "converted" or part.localSourceObject != source_name:
        raise ValueError("missing self-contained native occurrence")
    if not part.ViewObject.Visibility or source.ViewObject.Visibility or not part.fixedPosition:
        raise ValueError("local display or fixed pose not persisted")
    _same(expected, part.Shape)
    if test_update:
        from a2p_convertPart import updateConvertedPart
        updateConvertedPart(doc, part)
        _same(expected, part.Shape)
    return part.Shape.copy()
