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

    def test_import_keeps_provenance_and_rejects_partial_batch(self):
        from jarvis.server.import_memory import import_file

        with TemporaryDirectory() as directory:
            path = Path(directory)
            database = path / "memory.sqlite"
            file = path / "notes.json"
            file.write_text('[{"text":"Note","source":"Claude"},{"text":"","source":"ChatGPT"}]')
            with self.assertRaises(ValueError):
                import_file(database, "personal", file)
            self.assertEqual(Memory(database).search("personal"), [])
            file.write_text('[{"text":"Note","source":"Claude"}]')
            self.assertEqual(import_file(database, "personal", file), 1)
            self.assertEqual(import_file(database, "personal", file), 0)
            self.assertEqual(Memory(database).search("personal")[0]["source"], "Claude")
            self.assertEqual(Memory(database).search("work"), [])

    def test_export_separates_realms_and_refuses_overwrite(self):
        from jarvis.server.export_memory import export_file
        from jarvis.server.import_memory import import_file

        with TemporaryDirectory() as directory:
            path = Path(directory)
            source, destination = path / "memory.sqlite", path / "export.json"
            memory = Memory(source)
            memory.remember("personal", "Un souvenir", "Note")
            memory.remember("work", "Un dossier", "TAF")
            self.assertEqual(export_file(source, "personal", destination), 1)
            with self.assertRaises(FileExistsError):
                export_file(source, "work", destination)
            restored = path / "restored.sqlite"
            self.assertEqual(import_file(restored, "personal", destination), 1)
            self.assertEqual(Memory(restored).search("personal")[0]["body"], "Un souvenir")
            self.assertEqual(Memory(restored).search("work"), [])

    def test_correction_is_versioned_and_deletion_erases_history(self):
        with TemporaryDirectory() as directory:
            memory = Memory(Path(directory) / "memory.sqlite")
            memory.remember("personal", "Avant", "source 1")
            note_id = memory.search("personal")[0]["id"]
            self.assertFalse(memory.revise("work", note_id, "Non", "source 2"))
            self.assertTrue(memory.revise("personal", note_id, "Après", "source 2"))
            self.assertEqual(memory.search("personal")[0]["body"], "Après")
            self.assertEqual(memory.history("personal", note_id)[0]["body"], "Avant")
            self.assertEqual(memory.history("work", note_id), [])
            memory.delete("personal", note_id)
            self.assertEqual(memory.history("personal", note_id), [])

    def test_semantic_search_ranks_without_embedding_the_other_realm(self):
        with TemporaryDirectory() as directory:
            memory = Memory(Path(directory) / "memory.sqlite")
            memory.remember("personal", "Fret aérien", "Note")
            memory.remember("personal", "Cuisine", "Note")
            memory.remember("work", "Donnée confidentielle", "TAF")
            vectors = {"transport": [1.0, 0.0], "Fret aérien": [.8, .2], "Cuisine": [0.0, 1.0]}
            result = memory.semantic_search("personal", "transport", vectors.__getitem__)
            self.assertEqual([item["body"] for item in result["items"]], ["Fret aérien"])
            self.assertFalse(result["truncated"])

    def test_semantic_batches_only_include_recent_notes_from_the_requested_realm(self):
        from unittest.mock import Mock

        with TemporaryDirectory() as directory:
            memory = Memory(Path(directory) / "memory.sqlite")
            for item in ("Plus ancienne", "Récente", "Dernière"):
                memory.remember("personal", item, "source")
            memory.remember("work", "Travail privé", "source")
            batch = Mock(return_value=[[1, 0], [0, 1]])
            result = memory.semantic_search("personal", "requête", lambda _: [1, 0],
                                            batch=batch, candidate_limit=2)
            batch.assert_called_once_with(["Dernière", "Récente"])
            self.assertTrue(result["truncated"])
            self.assertEqual([item["body"] for item in result["items"]], ["Dernière"])
