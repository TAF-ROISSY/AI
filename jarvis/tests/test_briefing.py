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

    def test_microsoft_reads_are_assembled_with_partial_data_flag(self):
        from unittest.mock import Mock
        from jarvis.server.briefing import microsoft_briefing

        client = Mock()
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        client.inbox.return_value = {"items": [{"id": "M1", "subject": "Urgent", "importance": "high", "isRead": False}]}
        client.calendar.return_value = {"items": [{"subject": "Réunion", "start": {
            "timeZone": "UTC", "dateTime": "2026-11-29T10:00:00"}}], "truncated": True}
        client.tasks.return_value = {"items": [{"title": "À traiter", "status": "notStarted"}]}
        result = microsoft_briefing(client, {"sub": "me"}, now, now + timedelta(days=1), "tasks")
        self.assertEqual(result["meetings"][0]["title"], "Réunion")
        self.assertEqual(result["mail"][0]["source"], "M1")
        self.assertEqual(result["undated_or_invalid"], 1)
        self.assertTrue(result["partial"])
