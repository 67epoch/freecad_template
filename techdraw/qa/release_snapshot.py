"""Content-bound snapshots for a run: check and publish the very same bytes."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

LEDGERS=('checks_v1.json','dimension_audit.json','源码/requirements_by_drawing.json')
PAGE_DIRS={'svg':('SVG','.svg'),'pdf':('PDF','.pdf'),'native':('FCStd','.FCStd')}
RISKY_GRAPHICS={'.svg','.pdf','.fcstd','.stp','.step','.dwg','.dxf'}

class SnapshotError(ValueError):
    pass

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def _relative(value):
    p=Path(value)
    if p.is_absolute() or not p.parts or '..' in p.parts or '.' in p.parts or str(p)!=value:
        raise SnapshotError(f'invalid relative deliverable path: {value}')
    return p

def _regular(root,rel):
    p=root
    for bit in _relative(rel).parts:
        p=p/bit
        if p.is_symlink():raise SnapshotError(f'symlink in deliverables: {rel}')
    if not p.is_file():raise SnapshotError(f'missing required deliverable: {rel}')
    return p

def _read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode):raise SnapshotError(f'not a regular file: {path.name}')
        data=f.read()
        t=os.fstat(f.fileno())
    if (s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(t.st_size,t.st_mtime_ns,t.st_ctime_ns):
        raise SnapshotError(f'file modified while reading: {path.name}')
    return data

def inventory(root):
    """Only files which have a defined gate enter a certified release."""
    root=Path(root)
    ledger=json.loads(_read(_regular(root,LEDGERS[0])))
    pages=[x['drawing'] for x in ledger['pages']]
    if not pages or len(set(pages))!=len(pages) or any(not n or Path(n).name!=n or n in ('.','..') for n in pages):
        raise SnapshotError('missing, invalid or duplicate sheet names')
    files={rel:'ledger' for rel in LEDGERS}
    for kind,(directory,ext) in PAGE_DIRS.items():
        f=root/directory
        if not f.is_dir() or f.is_symlink():raise SnapshotError(f'missing flat deliverable folder: {directory}')
        names={p.name for p in f.iterdir() if p.suffix.lower() in RISKY_GRAPHICS}
        want={n+ext for n in pages}
        if names!=want:
            raise SnapshotError(f'{directory}: page/artifact set mismatch: missing {sorted(want-names)}, extra {sorted(names-want)}')
        files.update({str(Path(directory)/name):kind for name in want})
    return pages,files

def _aggregate(sha_by_file):
    return hashlib.sha256(json.dumps(sha_by_file,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

class Snapshot:
    def __init__(self,source,frozen):
        self.source=Path(source).resolve();self.frozen=Path(frozen)
        self.pages,self.files=inventory(self.source)
        self.hashes={}
        for rel in sorted(self.files):
            data=_read(_regular(self.source,rel))
            p=self.frozen/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            p.chmod(0o444)
            self.hashes[rel]=hashlib.sha256(data).hexdigest()
        self.content_id=_aggregate(self.hashes)
        self.verify_input()

    def verify_input(self):
        pages,files=inventory(self.source)
        if pages!=self.pages or files!=self.files:raise SnapshotError('drawing or evidence set changed; start a new QA run')
        for rel,h in self.hashes.items():
            if hashlib.sha256(_read(_regular(self.source,rel))).hexdigest()!=h:
                raise SnapshotError(f'input was edited; re-render and test again: {rel}')

    def verify_frozen(self):
        pp,ff=inventory(self.frozen)
        if pp!=self.pages or ff!=self.files:raise SnapshotError('snapshot inventory changed inside verification')
        for rel,h in self.hashes.items():
            if sha(_regular(self.frozen,rel))!=h:raise SnapshotError(f'verified snapshot changed: {rel}')

    def archive(self,dest,proof):
        self.verify_frozen();self.verify_input();dest=Path(dest).resolve()
        if dest.is_relative_to(self.source) or dest.exists():raise SnapshotError('publish to a new ZIP outside the working directory')
        if not proof.get('passed') or proof.get('snapshot_id')!=self.content_id:
            raise SnapshotError('missing passed report with exact byte binding')
        expected=set(self.pages)
        for k in ('line_styles','svg_ink','pdf_readback','native_readback'):
            result=proof.get(k,{})
            if set(result)!=expected or not all(v.get('passed') for v in result.values()):
                raise SnapshotError(f'{k}: incomplete fresh proof for required sheets')
        if proof.get('artifacts_sha256')!=self.hashes:raise SnapshotError('passed proof lists different hashes')
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.qa-',suffix='.tmp',delete=False) as f:tmp=Path(f.name)
            with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
                for rel,h in sorted(self.hashes.items()):
                    data=_read(_regular(self.frozen,rel))
                    if hashlib.sha256(data).hexdigest()!=h:raise SnapshotError(f'bytes changed while creating ZIP: {rel}')
                    z.writestr(rel,data)
                z.writestr('出图门禁.json',json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
            with ZipFile(tmp) as z:
                if set(z.namelist())!=set(self.hashes)|{'出图门禁.json'} or z.testzip() is not None:
                    raise SnapshotError('ZIP page set or integrity failure')
                for rel,h in self.hashes.items():
                    if hashlib.sha256(z.read(rel)).hexdigest()!=h:raise SnapshotError(f'ZIP contains stale bytes: {rel}')
            self.verify_input()
            os.link(tmp,dest)
        finally:
            if tmp:tmp.unlink(missing_ok=True)
