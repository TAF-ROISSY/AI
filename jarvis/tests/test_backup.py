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
