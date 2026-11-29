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
