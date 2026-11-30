import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from jarvis.server.memory import Memory


@unittest.skipUnless(os.name == "posix", "Sélection de recette POSIX")
class StagingReleaseTest(unittest.TestCase):
    def test_select_and_rollback_preserve_copies_and_reject_stale_decisions(self):
        from jarvis.server.staging_release import select, stage

        with TemporaryDirectory() as directory:
            root = Path(directory)
            staging = root / "staging"
            backup = root / "backup.sqlite"
            Memory(backup).remember("personal", "fixture", "test")
            report = {"tests_passed": True, "security_passed": True,
                      "scenarios": {"health": {"latency_ms": 1, "cost_cents": 0}},
                      "changed_files": ["jarvis/index.html"]}
            baseline = root / "baseline.json"
            baseline.write_text(json.dumps(report))
            candidate = root / "candidate.json"

            def build(label):
                archive = root / (label + ".tar")
                with tarfile.open(archive, "w") as package:
                    for name in ("jarvis/index.html", "jarvis/server/preview.py"):
                        contents = label.encode()
                        member = tarfile.TarInfo(name)
                        member.size = len(contents)
                        package.addfile(member, io.BytesIO(contents))
                digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                candidate.write_text(json.dumps({**report, "artifact_sha256": digest}))
                with self.assertRaises(ValueError):
                    stage(staging, archive, "0" * 64, backup, baseline, candidate, {"jarvis/index.html"})
                stage(staging, archive, digest, backup, baseline, candidate, {"jarvis/index.html"})
                return digest

            first = build("first")
            second = build("second")
            self.assertIsNone(select(staging, first, None))
            self.assertEqual(select(staging, second, first), "release-" + first)
            with self.assertRaises(ValueError):
                select(staging, first, first)
            active = staging / "current"
            self.assertEqual((active / "jarvis/index.html").read_text(), "second")
            Memory(active / "memory.sqlite").remember("personal", "unique au candidat", "test")
            self.assertEqual(select(staging, first, second), "release-" + second)
            self.assertEqual((active / "jarvis/index.html").read_text(), "first")
            self.assertEqual([row["body"] for row in Memory(active / "memory.sqlite").search("personal")], ["fixture"])
