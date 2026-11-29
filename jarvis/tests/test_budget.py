import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.budget import Budget, BudgetExceeded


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
