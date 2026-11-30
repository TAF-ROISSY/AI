import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest

from jarvis.server.host_check import inspect_host
from jarvis.server.preview import make_server


class HostCheckTest(unittest.TestCase):
    def test_running_preview_and_initialized_database_pass(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "jarvis.sqlite"
            with make_server(0, "host-check-fixture", database) as server:
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    result = inspect_host(database, minimum_free_mib=1, port=server.server_port)
                    self.assertTrue(result["ok"], result)
                    self.assertEqual(set(result["checks"]), {"sqlite", "disk", "service"})
                finally:
                    server.shutdown()
                    thread.join()

    def test_cli_fails_without_creating_database(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "missing.sqlite"
            completed = subprocess.run(
                [sys.executable, "-m", "jarvis.server.host_check", "--database", str(database),
                 "--minimum-free-mib", "1000000000000"],
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 1, completed.stderr)
            checks = json.loads(completed.stdout)["checks"]
            self.assertFalse(checks["sqlite"]["ok"])
            self.assertFalse(checks["disk"]["ok"])
            self.assertFalse(database.exists())

    def test_published_failure_and_recovery_are_durable_across_invocations(self):
        from jarvis.server.budget import Budget
        from jarvis.server.missions import Missions

        with TemporaryDirectory() as directory:
            database = Path(directory) / "jarvis.sqlite"
            Budget(database)
            Missions(database)
            command = [sys.executable, "-m", "jarvis.server.host_check", "--database",
                       str(database), "--publish", "--minimum-free-mib"]

            def run(limit, expected_code, expected_alert):
                completed = subprocess.run([*command, limit], capture_output=True, check=False)
                self.assertEqual(completed.returncode, expected_code, completed.stderr)
                self.assertEqual(json.loads(completed.stdout)["publication"],
                                 {"ok": True, "alert_created": expected_alert})

            run("1", 0, False)
            run("1000000000000", 1, True)
            run("1000000000000", 1, False)
            run("1", 0, True)
            run("1", 0, False)
            self.assertCountEqual([row["detail"] for row in Missions(database).list(inbox=True)], [
                "Supervision JARVIS : contrôles en échec (disk).",
                "Supervision JARVIS : contrôles rétablis.",
            ])
