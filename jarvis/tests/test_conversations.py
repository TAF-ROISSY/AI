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
