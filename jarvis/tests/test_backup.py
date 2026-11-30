import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.backup import copy_database
from jarvis.server.memory import Memory
from jarvis.server.missions import Missions


class BackupTest(unittest.TestCase):
    def test_backup_restores_memory_and_missions_to_new_database(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            source, backup, restored = (path / name for name in ("source.db", "backup.db", "restored.db"))
            Memory(source).remember("work", "Dossier", "source")
            mission = Missions(source).schedule("Rapport", 1)
            copy_database(source, backup)
            copy_database(backup, restored)
            self.assertEqual(Memory(restored).search("work")[0]["body"], "Dossier")
            self.assertEqual(Missions(restored).list()[0]["id"], mission)
            with self.assertRaises(FileExistsError):
                copy_database(backup, restored)

    def test_encrypted_restore_rejects_bad_key_and_tampering(self):
        from importlib.util import find_spec
        import os

        if find_spec("cryptography") is None:
            self.skipTest("Dépendance de sauvegarde facultative")
        from jarvis.server.encrypted_backup import transfer

        with TemporaryDirectory() as directory:
            root = Path(directory)
            source, encrypted, restored = (root / name for name in ("source.sqlite", "backup.enc", "restored.sqlite"))
            Memory(source).remember("personal", "fixture confidentielle", "test")
            key = os.urandom(32)
            transfer("create", source, encrypted, key)
            self.assertNotIn(b"fixture confidentielle", encrypted.read_bytes())
            with self.assertRaises(ValueError):
                transfer("restore", encrypted, restored, os.urandom(32))
            self.assertFalse(restored.exists())
            transfer("restore", encrypted, restored, key)
            self.assertEqual(Memory(restored).search("personal")[0]["body"], "fixture confidentielle")
            with self.assertRaises(FileExistsError):
                transfer("restore", encrypted, restored, key)
            raw = bytearray(encrypted.read_bytes())
            raw[len(raw) // 2] ^= 1
            encrypted.write_bytes(raw)
            with self.assertRaises(ValueError):
                transfer("restore", encrypted, root / "tampered.sqlite", key)
            self.assertFalse((root / "tampered.sqlite").exists())
            self.assertFalse(list(root.glob(".jarvis-backup-*")))
