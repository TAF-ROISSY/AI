import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from jarvis.server.followups import FollowUps
from jarvis.server.missions import Missions


class FollowUpsTest(unittest.TestCase):
    def test_followup_persists_and_alerts_only_once_then_closes_on_incoming_message(self):
        with TemporaryDirectory() as directory:
            db = Path(directory) / "db.sqlite"
            FollowUps(db).add("fixture=", 1, "Devis", 100)
            followups, missions = FollowUps(db), Missions(db)
            graph = Mock()
            graph.incoming_thread.return_value = {"items": [], "truncated": False}
            for stamp in (160, 200):
                output = followups.inspect(graph, {"sub": "owner"}, stamp, alert=missions.ingest_alert)
                self.assertIn("échéance atteinte", output)
            self.assertEqual(len(missions.list(inbox=True)), 1)
            graph.incoming_thread.return_value = {"items": [{"id": "incoming"}], "truncated": False}
            self.assertIn("Nouveau message reçu",
                          followups.inspect(graph, {"sub": "owner"}, 300, alert=missions.ingest_alert))
            self.assertEqual(followups.inspect(graph, {"sub": "owner"}, 400, alert=missions.ingest_alert),
                             "Aucun suivi de réponse en cours.")
