import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.facts import Facts


class FactsTest(unittest.TestCase):
    def test_contradiction_requires_owner_choice_and_does_not_cross_realms(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "facts.sqlite"
            initial = Facts(database)
            initial.declare("personal", "Ville", "Paris")
            initial.declare("work", "ville", "Roissy")
            candidate, state = initial.declare("personal", "ville", "Lyon")
            self.assertEqual(state, "pending")
            self.assertEqual(initial.declare("personal", "VILLE", "lyon"), (candidate, "pending"))
            store = Facts(database)
            self.assertEqual(store.conflicts("personal"), [
                {"id": candidate, "label": "ville", "current": "Paris", "proposed": "Lyon"},
            ])
            self.assertEqual(store.conflicts("work"), [])
            self.assertFalse(store.resolve("work", candidate, accept=True))
            self.assertTrue(store.resolve("personal", candidate, accept=True))
            self.assertEqual(store.conflicts("personal"), [])
            _, state = store.declare("personal", "ville", "Paris")
            self.assertEqual(state, "pending")
