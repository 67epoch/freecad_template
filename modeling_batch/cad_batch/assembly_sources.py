"""Validate carried source files before allowing an assembly refresh or release."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path, PurePosixPath
import re


@dataclass(frozen=True, slots=True)
class SourceIdentity:
    relative_path: str
    sha256: str


def checked_source(assembly: Path, project_root: Path, source: SourceIdentity) -> Path:
    """Resolve an exact relative FCStd, with no search, basename fallback, or cached substitute."""
    if not re.fullmatch(r"[a-f0-9]{64}", source.sha256):
        raise ValueError("invalid SHA-256 identity")
    raw = source.relative_path
    rel = PurePosixPath(raw)
    if (not raw.startswith(("./", "../")) or rel.is_absolute() or "\\" in raw
            or ":" in raw or "\0" in raw or rel.suffix.lower() != ".fcstd"):
        raise ValueError("a portable relative native path is required")
    root = Path(project_root).resolve(strict=True)
    a = Path(assembly).resolve(strict=True)
    if root not in a.parents or a.suffix.lower() != ".fcstd" or not a.is_file():
        raise ValueError("assembly is outside the declared project")
    child = (a.parent / rel).resolve(strict=True)
    if root not in child.parents or child.suffix.lower() != ".fcstd" or not child.is_file() or child == a:
        raise ValueError("invalid child outside the declared project or equal to its parent")
    with child.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != source.sha256:
            raise ValueError("child content does not match its approved source")
    return child
