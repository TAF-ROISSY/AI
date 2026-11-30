import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import time
from tempfile import TemporaryDirectory

from jarvis.server.budget import Budget, BudgetExceeded
from jarvis.server.missions import Missions


class BudgetTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "usage.sqlite"
        self.budget = Budget(self.path)

    def test_reserve_and_settle(self):
        self.assertTrue(self.budget.reserve("first", 200, is_test=True))
        self.assertFalse(Budget(self.path).reserve("first", 1))
        with self.assertRaises(BudgetExceeded):
            self.budget.reserve("second", 1, is_test=True)
        self.assertTrue(self.budget.settle("first", 175))
        self.assertTrue(self.budget.reserve("third", 25, is_test=True))

    def test_concurrent_calls_cannot_both_use_the_same_budget(self):
        def reserve(request_id):
            try:
                return self.budget.reserve(request_id, 1_100)
            except BudgetExceeded:
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sum(executor.map(reserve, ["first", "second"])), 1)

    def test_confirmed_overrun_is_recorded(self):
        self.budget.reserve("first", 1_999)
        self.assertFalse(self.budget.settle("first", 2_001))
        with self.assertRaises(BudgetExceeded):
            self.budget.reserve("second", 1)

    def test_overview_distinguishes_pending_cost_and_remaining_amounts(self):
        self.budget.reserve("waiting", 100, is_test=True)
        self.budget.reserve("done", 50)
        self.budget.settle("done", 25)
        status = self.budget.overview()
        self.assertEqual(status["monthly_committed_cents"], 125)
        self.assertEqual(status["monthly_pending_cents"], 100)
        self.assertEqual(status["monthly_remaining_cents"], 1875)
        self.assertEqual(status["test_remaining_cents"], 100)
        self.assertEqual(status["test_alert_percent"], 50)
        self.assertEqual(status["monthly_alert_percent"], 0)

    def test_breakdown_survives_legacy_database_and_separates_models(self):
        import sqlite3

        with sqlite3.connect(self.path) as conn:
            conn.execute("ALTER TABLE ai_usage DROP COLUMN provider")
            conn.execute("ALTER TABLE ai_usage DROP COLUMN model")
            conn.execute("ALTER TABLE ai_usage DROP COLUMN connector")
        budget = Budget(self.path)
        budget.reserve("legacy", 10)
        budget.reserve("new", 20, provider="fixture", model="m1", connector="fixture.text")
        budget.settle("new", 15)
        self.assertEqual(budget.overview()["by_model"], [
            {"provider": None, "model": None, "charged_cents": 0, "pending_cents": 10},
            {"provider": "fixture", "model": "m1", "charged_cents": 15, "pending_cents": 0},
        ])

        self.assertEqual(budget.overview()["by_connector"], [
            {"connector": None, "charged_cents": 0, "pending_cents": 10},
            {"connector": "fixture.text", "charged_cents": 15, "pending_cents": 0},
        ])

    def test_persistent_provider_limit_and_realm_breakdown_under_concurrency(self):
        from concurrent.futures import ThreadPoolExecutor

        configured = Budget(self.path, provider_limits={"openai": 100})

        def reserve(index):
            try:
                resumed = Budget(self.path)
                return resumed.reserve(str(index), 60, provider="openai", model="fixture",
                                       realm="personal", purpose="collaboration")
            except BudgetExceeded:
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(reserve, range(2))).count(True), 1)
        overview = configured.overview()
        self.assertEqual(overview["provider_limits"], [
            {"provider": "openai", "limit_cents": 100, "committed_cents": 60, "remaining_cents": 40},
        ])
        self.assertEqual(overview["by_purpose"], [
            {"realm": "personal", "purpose": "collaboration", "charged_cents": 0, "pending_cents": 60},
        ])
        self.assertTrue(configured.reserve("second-provider", 80, provider="gemini", realm="work"))

    def test_mission_totals_survive_reopening_and_exclude_unassigned_costs(self):
        self.budget.reserve("draft", 30, mission_id="project")
        self.budget.settle("draft", 20)
        self.budget.reserve("review", 15, mission_id="project")
        self.budget.reserve("unassigned", 40)
        status = Budget(self.path).overview()
        self.assertEqual(status["monthly_committed_cents"], 75)
        self.assertEqual(status["by_mission"], [
            {"mission_id": "project", "charged_cents": 20, "pending_cents": 15},
        ])

    def test_budget_alerts_keep_stable_ids_across_workers_and_months(self):
        budget = Budget(self.path, provider_limits={"openai": 200})
        missions = Missions(self.path)
        now = int(time())
        budget.reserve("first", 180, is_test=True, provider="openai")
        budget.reserve("monthly", 1_820)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda _: budget.publish_alerts(now, missions.ingest_alert), range(2)))
        alerts = missions.list(inbox=True)
        self.assertEqual({row["detail"] for row in alerts}, {
            "Budget des tests IA : seuil de 90 % atteint (charges et réservations cumulées).",
            "Budget IA mensuel openai : seuil de 90 % atteint (charges et réservations cumulées).",
            "Budget IA mensuel : seuil de 100 % atteint (charges et réservations cumulées).",
        })
        self.assertEqual(len(alerts), 3)
        for row in alerts:
            missions.mark_read(row["id"], now)
        Budget(self.path).publish_alerts(now, Missions(self.path).ingest_alert)
        self.assertEqual(missions.list(inbox=True), [])

        next_month = now + 35 * 86_400
        budget.publish_alerts(next_month, missions.ingest_alert)
        self.assertEqual(missions.list(inbox=True), [])
