from datetime import datetime, timedelta, timezone
import unittest

from jarvis.server.briefing import build_briefing


class BriefingTest(unittest.TestCase):
    def test_future_events_open_tasks_and_unread_urgent_mail(self):
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        past = now - timedelta(days=1)
        result = build_briefing(now, meetings=[{"title": "Ancien", "when": past},
                                                {"title": "Arrivée", "when": now}],
                                tasks=[{"title": "Retard", "when": past, "status": "open"},
                                       {"title": "Fini", "when": past, "status": "done"}],
                                mail=[{"title": "Important", "urgent": True, "read": False, "source": "M1"}])
        self.assertEqual([item["title"] for item in result["meetings"]], ["Arrivée"])
        self.assertEqual([item["title"] for item in result["tasks"]], ["Retard"])
        self.assertEqual(result["mail"], [{"title": "Important", "source": "M1"}])
