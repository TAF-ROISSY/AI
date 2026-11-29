import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.devices import Devices
from jarvis.server.owner import Owner


class DevicesTest(unittest.TestCase):
    def test_owner_enrollment_expiry_and_revocation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "devices.sqlite"
            owner = Owner("issuer", "me")
            claims = {"iss": "issuer", "sub": "me"}
            store = Devices(path, owner)
            with self.assertRaises(PermissionError):
                store.enroll({}, "Windows", 10)
            credential = store.enroll(claims, "Mac", 10)
            restarted = Devices(path, owner)
            identity = restarted.require(credential, 11)
            with self.assertRaises(PermissionError):
                restarted.require(credential, 10 + 30 * 86400)
            self.assertTrue(restarted.revoke(claims, identity))
            with self.assertRaises(PermissionError):
                restarted.require(credential, 11)
            self.assertNotIn(credential.split(".")[1].encode(), path.read_bytes())

    def test_emergency_stop_revokes_existing_devices_and_survives_restart(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "devices.sqlite"
            owner, claims = Owner("issuer", "me"), {"iss": "issuer", "sub": "me"}
            store = Devices(path, owner)
            old = store.enroll(claims, "Mac", 10)
            store.stop(claims)
            restarted = Devices(path, owner)
            with self.assertRaises(PermissionError):
                restarted.require(old, 11)
            with self.assertRaises(PermissionError):
                restarted.enroll(claims, "Windows", 11)
            restarted.resume(claims)
            new = restarted.enroll(claims, "Windows", 12)
            self.assertTrue(restarted.require(new, 13))
            with self.assertRaises(PermissionError):
                restarted.require(old, 13)

    def test_agent_transport_allows_only_a_pinned_https_server_or_loopback(self):
        from jarvis.server.agent_cli import report_url

        self.assertEqual(report_url(8765), "http://127.0.0.1:8765/api/v1/devices/report")
        self.assertEqual(report_url(8765, "https://private.example.test/preview/"),
                         "https://private.example.test/preview/api/v1/devices/report")
        for value in ("http://private.example.test", "https://user@example.test",
                      "https://example.test?secret", "https://example.test#fragment"):
            with self.assertRaises(ValueError):
                report_url(8765, value)
