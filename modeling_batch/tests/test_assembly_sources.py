import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from shutil import copytree

from cad_batch.assembly_sources import SourceIdentity, checked_source


class AssemblySources(unittest.TestCase):
    def test_relocation_and_decoy(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            a = p / "old"
            a.mkdir()
            (a / "assembly.FCStd").write_bytes(b"assembly")
            (a / "part.FCStd").write_bytes(b"part")
            b = p / "new"
            copytree(a, b)
            a.rename(p / "decoy")
            identity = SourceIdentity("./part.FCStd", sha256(b"part").hexdigest())
            self.assertEqual(checked_source(b / "assembly.FCStd", b, identity), b / "part.FCStd")
            (b / "part.FCStd").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "does not match"):
                checked_source(b / "assembly.FCStd", b, identity)
            (b / "part.FCStd").unlink()
            with self.assertRaises(FileNotFoundError):
                checked_source(b / "assembly.FCStd", b, identity)

    def test_no_path_escape_or_self_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            r = p / "project"
            r.mkdir()
            a = r / "assembly.FCStd"
            a.write_bytes(b"expected")
            (p / "external.FCStd").write_bytes(b"expected")
            (r / "symlink.FCStd").symlink_to(p / "external.FCStd")
            for path in ("../external.FCStd", str(p / "external.FCStd"), "./symlink.FCStd", "./assembly.FCStd", "C:/part.FCStd", "part.FCStd"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    checked_source(a, r, SourceIdentity(path, sha256(b"expected").hexdigest()))
