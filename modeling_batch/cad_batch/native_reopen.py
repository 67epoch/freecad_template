"""Same-version native model round-trip check for staged files."""
from __future__ import annotations

from pathlib import Path
from collections.abc import Iterable

from .modeling import _closed
from .signature import capture


def verify_native_reopen(
    path: Path, *, expected_digest: str, features: Iterable[str],
    linked_proofs: Iterable[str] = (), body_name: str = "Body",
) -> str:
    """Recompute named features and validate the body and each linked proof.

    Only staged files are accepted by the callers. It never saves or changes
    a document on disk. The named CAD objects are recipe-level feature IDs,
    not transient B-Rep face names.
    """
    import FreeCAD as A

    proposed = Path(path).resolve(strict=True)
    if proposed.suffix != ".FCStd" or not proposed.is_file():
        raise ValueError("a closed staged FCStd file is required")
    checks = tuple(linked_proofs)
    recompute = tuple(dict.fromkeys((*features,*checks)))
    if not recompute or not all(q.isidentifier() for q in (*recompute,body_name)):
        raise ValueError("explicit named features are required")
    for opened in A.listDocuments().values():
        if opened.FileName and Path(opened.FileName).resolve() == proposed:
            raise ValueError("refusing to touch a currently open document")
    doc = A.openDocument(str(proposed))
    try:
        for name in recompute:
            obj = doc.getObject(name)
            if obj is None:
                raise ValueError(f"missing expected feature: {name}")
            obj.touch()
        doc.recompute()
        body = doc.getObject(body_name)
        if body is None:
            raise ValueError("missing native body")
        digest = capture(_closed(body)).digest()
        if digest != expected_digest:
            raise ValueError("native body changes after reopening and recompute")
        for name in checks:
            proof = doc.getObject(name)
            shape = getattr(proof,"Shape",None)
            if shape is None or shape.isNull() or not shape.isValid():
                raise ValueError(f"invalid linked proof after reopen: {name}")
        return digest
    finally:
        A.closeDocument(doc.Name)
