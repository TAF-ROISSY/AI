import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.conversations import Conversations


class ConversationsTest(unittest.TestCase):
    def test_reopens_same_session_and_does_not_adopt_a_client_selected_session(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "state.sqlite"
            chosen = "0" * 32
            first = Conversations(path).record(chosen, "Salut", "Bonjour")
            self.assertNotEqual(chosen, first)
            restarted = Conversations(path)
            self.assertEqual(restarted.record(first, "Suite", "D'accord"), first)
            self.assertEqual([turn["message"] for turn in restarted.history(first)], ["Salut", "Suite"])
            self.assertEqual(restarted.history(chosen), [])
            restarted.delete(first)
            self.assertEqual(restarted.history(first), [])

    def test_recent_threads_use_first_message_and_latest_activity(self):
        with TemporaryDirectory() as directory:
            db = Conversations(Path(directory) / "db.sqlite")
            a = db.record(None, "Première demande", "R")
            b = db.record(None, "Autre fil", "R")
            db.record(a, "Activité récente", "R")
            self.assertEqual(db.recent(), [
                {"session_id": a, "title": "Première demande"},
                {"session_id": b, "title": "Autre fil"},
            ])
