import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.review_release import inspect


class ReleaseReviewTest(unittest.TestCase):
    def test_identical_scenarios_scope_and_approved_artifact_required(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            baseline, candidate, artifact = (root / name for name in ("baseline.json", "candidate.json", "release.tar"))
            artifact.write_bytes(b"packaged")
            report = {"tests_passed": True, "security_passed": True,
                      "scenarios": {"lookup": {"latency_ms": 250, "cost_cents": 0}}}
            baseline.write_text(json.dumps(report))
            changed = {"changed_files": ["jarvis/index.html"], "artifact_sha256": sha256(b"packaged").hexdigest()}
            candidate.write_text(json.dumps({**report, **changed}))
            self.assertTrue(inspect(baseline, candidate, artifact, {"jarvis/index.html"})["ready_for_review"])
            self.assertFalse(inspect(baseline, candidate, artifact, {"jarvis/sw.js"})["ready_for_review"])
            artifact.write_bytes(b"changed after test")
            self.assertFalse(inspect(baseline, candidate, artifact, {"jarvis/index.html"})["ready_for_review"])
            candidate.write_text(json.dumps({**report, **changed,
                "scenarios": {"other": {"latency_ms": 250, "cost_cents": 0}}}))
            with self.assertRaises(ValueError):
                inspect(baseline, candidate, artifact, {"jarvis/index.html"})
