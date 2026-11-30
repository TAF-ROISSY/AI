import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import unittest

from jarvis.server.credentials import owner_key


class CredentialsTest(unittest.TestCase):
    def test_reads_systemd_credential_and_rejects_ambiguous_sources(self):
        with TemporaryDirectory() as directory:
            key = secrets.token_urlsafe(24)
            input_file = Path(directory) / "jarvis-owner-key"
            input_file.write_text(key + "\n")
            input_file.chmod(0o600)
            self.assertEqual(owner_key({"CREDENTIALS_DIRECTORY": directory}), key)
            with self.assertRaises(ValueError):
                owner_key({"CREDENTIALS_DIRECTORY": directory, "JARVIS_PREVIEW_KEY": "fixture"})
            self.assertEqual(owner_key({"JARVIS_PREVIEW_KEY": "fixture"}), "fixture")

    @unittest.skipUnless(os.name == "posix", "Permissions POSIX")
    def test_rejects_shared_secret_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "insecure"
            path.write_text(secrets.token_urlsafe(24))
            path.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "privé"):
                owner_key({"JARVIS_PREVIEW_KEY_FILE": str(path)})
