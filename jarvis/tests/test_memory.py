import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.memory import Memory


class MemoryTest(unittest.TestCase):
    def test_persistence_scope_and_provenance(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "memory.sqlite"
            memory = Memory(path)
            self.assertTrue(memory.remember("work", "Échéance : 100%", "dossier"))
            self.assertFalse(memory.remember("work", "Échéance : 100%", "dossier"))
            self.assertTrue(memory.remember("personal", "Échéance de retour", "agenda"))
            memory = Memory(path)
            records = memory.search("work", "ÉCHÉANCE")
            self.assertEqual([row["source"] for row in records], ["dossier"])
            item_id = records[0]["id"]
            self.assertEqual(len(memory.search("work", "%")), 1)
            self.assertFalse(memory.delete("personal", item_id))
            self.assertTrue(memory.delete("work", item_id))
            self.assertEqual(memory.search("work"), [])
