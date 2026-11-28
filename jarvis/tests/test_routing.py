import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.budget import Budget, BudgetExceeded
from jarvis.server.routing import Route, ProviderUnavailable, complete


class RoutingTest(unittest.TestCase):
    def test_fallback_keeps_uncertain_charge_reserved_and_checks_realm(self):
        calls = []

        def unavailable(model, text):
            calls.append(model)
            raise ProviderUnavailable()

        def available(model, text):
            calls.append(model)
            return text.upper(), 50

        routes = [
            Route("personal", "private", frozenset({"personal"}), 1, available),
            Route("first", "one", frozenset({"work"}), 100, unavailable),
            Route("second", "two", frozenset({"work"}), 100, available),
        ]
        with TemporaryDirectory() as directory:
            budget = Budget(Path(directory) / "budget.sqlite")
            result = complete(routes, budget, "request", "work", "bonjour", is_test=True)
            self.assertEqual(result["reply"], "BONJOUR")
            self.assertEqual(result["provider"], "second")
            self.assertEqual(calls, ["one", "two"])
            with self.assertRaises(BudgetExceeded):
                budget.reserve("next", 51, is_test=True)
