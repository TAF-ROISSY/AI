import hashlib
import io
import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.memory import Memory
from jarvis.server.rollback import prepare


class RollbackTest(unittest.TestCase):
    def test_prepares_verified_package_and_restores_an_independent_database(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package, backup, target = (root / name for name in ("package.tar", "backup.db", "restored"))
            Memory(backup).remember("personal", "Version précédente", "recette")
            with tarfile.open(package, "w") as archive:
                for filename in ("jarvis/index.html", "jarvis/server/preview.py"):
                    info = tarfile.TarInfo(filename)
                    info.size = 2
                    archive.addfile(info, io.BytesIO(b"ok"))
            sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):
                prepare(package, "0" * 64, backup, target)
            self.assertFalse(target.exists())
            prepare(package, sha256, backup, target)
            self.assertEqual((target / "jarvis/index.html").read_bytes(), b"ok")
            restored = Memory(target / "memory.sqlite")
            self.assertEqual(restored.search("personal")[0]["body"], "Version précédente")
            restored.remember("personal", "Changement local", "recette")
            self.assertEqual(len(Memory(backup).search("personal")), 1)
            with self.assertRaises(FileExistsError):
                prepare(package, sha256, backup, target)

    def test_rejects_tar_links(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "package.tar"
            with tarfile.open(package, "w") as archive:
                info = tarfile.TarInfo("jarvis/link")
                info.type = tarfile.SYMTYPE
                info.linkname = "/tmp"
                archive.addfile(info)
            with self.assertRaises(ValueError):
                prepare(package, hashlib.sha256(package.read_bytes()).hexdigest(), root / "unused.db", root / "target")
            self.assertFalse((root / "target").exists())
