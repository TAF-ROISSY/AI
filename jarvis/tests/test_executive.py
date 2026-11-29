import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from jarvis.server.executive import Executive, draft_reply


class ExecutiveTest(unittest.TestCase):
    def test_briefing_preserves_icloud_when_microsoft_is_unavailable(self):
        graph, icloud = Mock(), Mock()
        icloud.unread.return_value = {"items": [{"subject": "Privé"}], "truncated": False}
        with patch("jarvis.server.executive.microsoft_briefing", side_effect=RuntimeError("transport")):
            text = Executive(graph, "fixture", icloud).briefing({"sub": "owner"}, datetime.now(timezone.utc))
        self.assertIn("momentanément indisponibles", text)
        self.assertIn("Privé", text)
        self.assertNotIn("transport", text)

    def test_draft_only_formats_explicit_content(self):
        self.assertIn("Confirmation", draft_reply(" Confirmation "))
        with self.assertRaises(ValueError):
            draft_reply(" ")

    def test_icloud_calendar_participates_in_briefing_with_zone_and_partial_status(self):
        calendar = Mock()
        calendar.events.return_value = {"items": [{"when": "2026-11-29T11:00:00+00:00",
            "title": "Réunion", "all_day": False}], "truncated": False, "omitted": 1}
        text = Executive(calendar=calendar).briefing({"sub": "owner"},
                                                     datetime(2026, 11, 29, 9, tzinfo=timezone.utc))
        self.assertIn("29/11 12:00 · Réunion", text)
        self.assertIn("résultats partiels", text)
