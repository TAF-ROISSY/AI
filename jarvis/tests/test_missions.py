import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.missions import Missions


class MissionsTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "store.sqlite"
        self.store = Missions(self.path)

    def test_priorities_persistence_and_read_receipt(self):
        low = self.store.schedule("Plus tard", 100, 3)
        high = self.store.schedule("Urgent", 100, 0)
        self.assertEqual(self.store.tick(99), 0)
        restarted = Missions(self.path)
        self.assertEqual(restarted.tick(100, limit=1), 1)
        self.assertEqual([row["id"] for row in restarted.list(inbox=True)], [high])
        self.assertTrue(restarted.mark_read(high, 101))
        self.assertEqual(restarted.list(inbox=True), [])
        self.assertTrue(restarted.cancel(low))
        self.assertEqual(restarted.tick(102), 0)
        self.assertFalse(restarted.cancel(high))

    def test_concurrent_workers_do_not_complete_a_mission_twice(self):
        self.store.schedule("Rappel unique", 100)
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(self.store.tick, [100, 100])), [0, 1])
        self.assertEqual(len(self.store.list(inbox=True)), 1)

    def test_recurring_mission_skips_missed_intervals_after_restart(self):
        self.store.schedule("Récurrent", 100, repeat_seconds=60)
        restarted = Missions(self.path)
        self.assertEqual(restarted.tick(245), 1)
        self.assertEqual(restarted.tick(245), 0)
        self.assertEqual(restarted.list()[0]["due"], 280)
        self.assertEqual(len(restarted.list(inbox=True)), 1)

    def test_external_alert_dedup_preserves_read_receipt(self):
        first, inserted = self.store.ingest_alert("test", "event-1", "Alerte", 100)
        self.assertTrue(inserted)
        self.assertTrue(self.store.mark_read(first, 101))
        self.assertEqual(Missions(self.path).ingest_alert("test", "event-1", "Alerte", 105), (first, False))
        self.assertEqual(self.store.list(inbox=True), [])

    def test_night_report_uses_paris_window_and_keeps_read_items(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from jarvis.server.mission_commands import handle

        paris = ZoneInfo("Europe/Paris")
        stamp = lambda day, hour: int(datetime(2026, 11, day, hour, tzinfo=paris).timestamp())
        self.store.ingest_alert("fixture", "before", "Avant la plage", stamp(28, 22))
        item, _ = self.store.ingest_alert("fixture", "night", "Pendant la nuit", stamp(29, 1))
        self.store.mark_read(item, stamp(29, 2))
        self.store.ingest_alert("fixture", "after", "Le matin", stamp(29, 7))
        self.assertEqual(handle(self.store, "/alertes-nuit", "", stamp(29, 8)), "Pendant la nuit")

    def test_urgent_reminder_is_available_as_an_urgent_inbox_item(self):
        from jarvis.server.mission_commands import handle

        handle(self.store, "/rappel-urgent", "0 Appeler", 100)
        self.store.tick(100)
        self.assertEqual(self.store.list(inbox=True)[0]["priority"], 1)

    def test_published_night_report_counts_all_alerts_once_across_clock_change(self):
        from datetime import date
        from jarvis.server.nightly_report import night_window, publish

        start, end = night_window(date(2026, 10, 25))
        self.assertEqual(end - start, 9 * 3600)
        self.store.ingest_alert("test", "before", "Avant", start - 1)
        self.store.ingest_alert("test", "boundary", "À 7 h", end)
        for index in range(27):
            self.store.ingest_alert("test", str(index), "Pendant", start + index)
        self.assertTrue(publish(self.store, start + 60))  # Rattrapage du bilan de la veille.
        self.assertTrue(publish(self.store, end))
        self.assertFalse(publish(self.store, end + 60))
        reports = [item["detail"] for item in self.store.list(inbox=True)
                   if item["detail"].startswith("Bilan de la nuit")]
        self.assertIn("Bilan de la nuit du 25/10/2026 : 27 alerte(s) entre 23 h et 7 h (Paris).", reports)
