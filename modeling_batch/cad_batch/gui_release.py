"""Persist the reviewed display state of a native single-part FreeCAD document."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

@dataclass(frozen=True, slots=True, kw_only=True)
class VisiblePart:
    object_name: str
    hidden_objects: tuple[str, ...] = ()

def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def _paths(source: Path, target: Path) -> tuple[Path, Path]:
    source, target = Path(source).resolve(), Path(target).resolve()
    if source.suffix.lower() != ".fcstd" or not source.is_file():
        raise ValueError("source must be an existing native FreeCAD file")
    if target.suffix.lower() != ".fcstd" or target.exists() or source == target:
        raise ValueError("target must be a new native FreeCAD file")
    return source, target

def _selected(doc, part):
    if not part.object_name or part.object_name in part.hidden_objects:
        raise ValueError("an explicit visible part and disjoint exclusions are required")
    shown = doc.getObject(part.object_name)
    hides = tuple(doc.getObject(n) for n in part.hidden_objects)
    if shown is None or any(o is None for o in hides):
        raise ValueError("one or more declared display objects are missing")
    s = shown.Shape
    if s.isNull() or not s.isValid() or not s.isClosed() or len(s.Solids) != 1:
        raise ValueError("the declared display object is not exactly one valid solid")
    return shown, hides

def _display_ancestors(obj):
    """Follow actual container membership, not dependency InList entries."""
    seen = {obj.Name}
    while True:
        parent = obj.getParentGeoFeatureGroup()
        if parent is None:
            return
        if parent.Name in seen:
            raise ValueError("display container cycle")
        seen.add(parent.Name)
        yield parent
        obj = parent


def audit_display(doc, part: VisiblePart):
    """Inspect an opened GUI document without changing its visibility."""
    shown, hidden = _selected(doc, part)
    ancestors = tuple(_display_ancestors(shown))
    for parent in ancestors:
        if parent.isDerivedFrom("PartDesign::Body") and parent.Tip != shown:
            raise ValueError("declared display object is a historical Body feature")
    if not shown.ViewObject.Visibility or any(not a.ViewObject.Visibility for a in ancestors):
        raise ValueError("expected display object is hidden, directly or by a container")
    if any(h.ViewObject.Visibility for h in hidden):
        raise ValueError("an excluded display object is visible")
    return shown.Shape


def finalize_display(source: Path, target: Path, part: VisiblePart, *, reopened_preview=None) -> str:
    """Save a new GUI-ready copy, reopen it, and require unchanged part geometry.

    Only handles single-part files, not assemblies with external links. The
    caller identifies the *formed* object; this function never selects a mesh,
    unfold, hidden alternative, or the largest shape on its own. An optional
    preview callback receives the checked B-rep from the first unmodified GUI
    reopen, never the pre-save shape.
    """
    import FreeCAD as app
    import FreeCADGui as gui
    source, target = _paths(source, target)
    old_hash = _sha256(source)
    copyfile(source, target)
    try:
        doc = app.openDocument(str(target))
        try:
            if any(hasattr(o, "sourceFile") for o in doc.Objects):
                raise ValueError("an external-reference assembly requires its own publication procedure")
            o, hidden = _selected(doc, part)
            original = o.Shape.copy()
            for h in hidden:
                h.Visibility = False
                h.ViewObject.Visibility = False
            o.Visibility = True
            o.ViewObject.Visibility = True
            view = gui.activeDocument().activeView()
            view.viewAxonometric()
            view.fitAll()
            doc.save()
        finally:
            app.closeDocument(doc.Name)
        with ZipFile(target) as archive:
            if "GuiDocument.xml" not in archive.namelist():
                raise ValueError("native GUI display data was not written")
        doc = app.openDocument(str(target))
        try:
            s = audit_display(doc, part)
            e = s.cut(original).Volume + original.cut(s).Volume
            if e > .002 or abs(s.Volume - original.Volume) > .002:
                raise ValueError("display finalization changed the original B-rep")
            if reopened_preview is not None:
                reopened_preview(s.copy())
        finally:
            app.closeDocument(doc.Name)
        if _sha256(source) != old_hash:
            raise ValueError("source file changed")
        return _sha256(target)
    except Exception:
        target.unlink(missing_ok=True)
        raise
