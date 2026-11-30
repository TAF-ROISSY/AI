import json
import os
import platform
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from jarvis.server.preview import make_server


class DeviceHttpTest(unittest.TestCase):
    def test_real_agent_reports_and_emergency_stop_prevents_followup(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "device.sqlite"
            with make_server(0, "owner-key", database) as server:
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    base = f"http://127.0.0.1:{server.server_port}/api/v1/devices"

                    def owner_request(path="", data=None, key="owner-key"):
                        body = None if data is None else json.dumps(data).encode()
                        headers = {"X-Jarvis-Key": key, "Content-Type": "application/json"}
                        with urlopen(Request(base + path, data=body, headers=headers), timeout=2) as reply:
                            return json.load(reply)

                    with self.assertRaises(HTTPError) as denied:
                        owner_request("/enroll", {"label": "Test"}, key="wrong")
                    self.assertEqual(denied.exception.code, 401)
                    credential = owner_request("/enroll", {"label": "Test"})["credential"]
                    command = [sys.executable, "-m", "jarvis.server.agent_cli", "report",
                               "--port", str(server.server_port)]
                    env = {**os.environ, "JARVIS_DEVICE_TOKEN": credential}
                    submitted = subprocess.run(command, env=env, capture_output=True, text=True,
                                               timeout=5, check=True)
                    record = owner_request()["items"][0]
                    self.assertEqual(record["id"], json.loads(submitted.stdout)["device_id"])
                    self.assertEqual(record["system"], platform.system())
                    self.assertTrue(record["active"])
                    self.assertNotIn(credential, json.dumps(record))

                    diagnostics = base.removesuffix("/devices") + "/diagnostics"
                    headers = {"X-Jarvis-Key": "owner-key", "Content-Type": "application/json"}
                    with urlopen(Request(diagnostics, headers=headers, data=json.dumps({"device_id": record["id"]}).encode()),
                                 timeout=2) as reply:
                        job_id = json.load(reply)["id"]
                    work = command.copy()
                    work[3] = "work-once"
                    done = subprocess.run(work, env=env, capture_output=True, text=True, timeout=5, check=True)
                    self.assertEqual(json.loads(done.stdout), {"processed": True, "job_id": job_id})
                    with urlopen(Request(diagnostics + "/" + job_id, headers=headers), timeout=2) as reply:
                        self.assertEqual(json.load(reply)["result"]["system"], platform.system())
                    idle = subprocess.run(work, env=env, capture_output=True, text=True, timeout=5, check=True)
                    self.assertEqual(json.loads(idle.stdout), {"processed": False})

                    other = owner_request("/enroll", {"label": "Autre appareil"})["credential"]
                    body = {"device_id": record["id"]}
                    with self.assertRaises(HTTPError) as denied_revoke:
                        owner_request("/revoke", body, key="wrong")
                    self.assertEqual(denied_revoke.exception.code, 401)
                    self.assertTrue(owner_request("/revoke", body)["revoked"])
                    self.assertFalse(owner_request("/revoke", body)["revoked"])
                    self.assertFalse({row["id"]: row["active"] for row in owner_request()["items"]}[record["id"]])
                    rejected = subprocess.run(command, env=env, capture_output=True, timeout=5)
                    self.assertNotEqual(rejected.returncode, 0)
                    subprocess.run(command, env={**env, "JARVIS_DEVICE_TOKEN": other},
                                   capture_output=True, timeout=5, check=True)

                    self.assertTrue(owner_request("/stop", {})["stopped"])
                    refused = subprocess.run(command, env={**env, "JARVIS_DEVICE_TOKEN": other}, capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertFalse(owner_request()["items"][0]["active"])
                    self.assertNotIn(credential, refused.stderr)
                finally:
                    server.shutdown()
                    thread.join()
