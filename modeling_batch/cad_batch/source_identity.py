"""Cache-key guard: never identify raw drawings by a bare local drawing number."""
from dataclasses import dataclass
import re

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
_SHA = re.compile(r"[a-f0-9]{64}\Z")

@dataclass(frozen=True, slots=True, kw_only=True)
class DrawingSource:
    vehicle: str
    drawing_code: str
    asset_id: str
    sha256: str

    def __post_init__(self):
        if not all(isinstance(v,str) and _TOKEN.fullmatch(v) and ".." not in v
                   for v in (self.vehicle,self.drawing_code,self.asset_id)):
            raise ValueError("expected namespaced drawing and safe immutable asset credentials")
        if not isinstance(self.sha256,str) or not _SHA.fullmatch(self.sha256):
            raise ValueError("expected verified SHA-256 fingerprint")

    @property
    def cache_key(self) -> tuple[str,str,str,str]:
        return (self.vehicle,self.drawing_code,self.asset_id,self.sha256)
