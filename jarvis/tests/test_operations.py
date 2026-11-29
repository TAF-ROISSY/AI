import platform
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.connectors import Connectors, Operation
from jarvis.server.local_agent import LocalAgent
from jarvis.server.maintenance import Evaluation, review


class OperationsTest(unittest.TestCase):
    def test_agent_lists_only_configured_folders_and_logs_denials(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            folder = base / "allowed"
            folder.mkdir()
            (folder / "example.txt").touch()
            (folder / "external").symlink_to(base, target_is_directory=True)
            audit = []
            registry = Connectors(LocalAgent({"documents": folder}).operations(),
                                  lambda *event: audit.append(event))
            permissions = {"agent:files:list"}
            self.assertEqual(
                registry.invoke("agent.list_folder", {"folder": "documents"},
                                actor="owner", permissions=permissions),
                ["example.txt"],
            )
            with self.assertRaises(PermissionError):
                registry.invoke("agent.list_folder", {"folder": ".."},
                                actor="owner", permissions=permissions)
            with self.assertRaises(PermissionError):
                registry.invoke("agent.system_info", {}, actor="owner", permissions=permissions)
            self.assertEqual(registry.invoke("agent.system_info", {}, actor="owner",
                                             permissions={"agent:system:read"})["system"],
                             platform.system())
            self.assertEqual([event[2] for event in audit],
                             ["authorized", "completed", "authorized", "failed", "denied",
                              "authorized", "completed"])
            self.assertTrue(all(len(event) == 3 for event in audit))

    def test_connector_does_not_execute_without_permission_or_audit(self):
        calls = []
        operations = {"example": Operation("example:read", calls.append)}

        def unavailable(*event):
            raise OSError("journal indisponible")

        registry = Connectors(operations, unavailable)
        with self.assertRaises(OSError):
            registry.invoke("example", {}, actor="owner", permissions={"example:read"})
        self.assertEqual(calls, [])

    def test_maintenance_checks_scope_and_regressions(self):
        baseline = Evaluation(True, True, 40, 10)
        safe = Evaluation(True, True, 35, 10)
        self.assertTrue(review(safe, baseline, affected_areas={"display"},
                               allowed_areas={"display"})["ready_for_review"])
        unsafe = Evaluation(True, False, 45, 11)
        result = review(unsafe, baseline, affected_areas={"permissions"}, allowed_areas={"display"})
        self.assertFalse(result["ready_for_review"])
        self.assertEqual(len(result["reasons"]), 4)

    def test_notification_quiet_hours_and_driving(self):
        from datetime import datetime, timezone
        from jarvis.server.notifications import channels

        night = datetime(2026, 7, 10, 21, 0, tzinfo=timezone.utc)
        morning = datetime(2026, 7, 11, 5, 0, tzinfo=timezone.utc)
        self.assertEqual(channels(1, "drive", night), ("inbox",))
        self.assertEqual(channels(0, "normal", night), ("inbox",))
        self.assertEqual(channels(0, "normal", night, critical_allowed=True), ("inbox", "push"))
        self.assertEqual(channels(1, "drive", morning), ("inbox", "voice"))

    def test_agent_cli_lists_a_folder_selected_at_launch(self):
        import io
        import json
        from jarvis.server.agent_cli import run

        with TemporaryDirectory() as directory:
            (Path(directory) / "note.txt").touch()
            out, audit = io.StringIO(), io.StringIO()
            run(["list", directory], output=out, journal=audit)
            self.assertEqual(json.loads(out.getvalue()), ["note.txt"])
            self.assertEqual([json.loads(line)["event"] for line in audit.getvalue().splitlines()],
                             ["authorized", "completed"])

    def test_maintenance_requires_an_exact_configured_file(self):
        from jarvis.server.maintenance import review_files

        allowed = {"jarvis/index.html"}
        self.assertTrue(review_files(["jarvis/index.html"], allowed_files=allowed)["ready_for_review"])
        denied = review_files(["jarvis/./index.html", "jarvis/server/budget.py"], allowed_files=allowed)
        self.assertEqual(denied["denied"], ["jarvis/./index.html", "jarvis/server/budget.py"])
        self.assertFalse(denied["ready_for_review"])

    def test_review_cannot_be_reused_for_a_different_artifact(self):
        from hashlib import sha256
        from jarvis.server.maintenance import review_artifact

        result = Evaluation(True, True, 25, 2)
        digest = sha256(b"reviewed").hexdigest()
        context = {"affected_areas": {"display"}, "allowed_areas": {"display"}}
        self.assertTrue(review_artifact(b"reviewed", digest, result, result, **context)["ready_for_review"])
        self.assertFalse(review_artifact(b"modified", digest, result, result, **context)["ready_for_review"])

    def test_maintenance_metrics_measure_p95_and_cost(self):
        from jarvis.server.maintenance import evaluate_runs

        measurements = [(10, 1)] * 19 + [(900, 2)]
        result = evaluate_runs(measurements, tests_passed=True, security_passed=True)
        self.assertEqual(result, Evaluation(True, True, 10, 21))
        with self.assertRaises(ValueError):
            evaluate_runs([(-1, 0)], tests_passed=True, security_passed=True)
