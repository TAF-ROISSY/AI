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

    def test_comparison_respects_provider_scope_and_remaining_budget(self):
        from unittest.mock import Mock
        from jarvis.server.routing import compare

        first, second = Mock(return_value=("A", 150)), Mock(return_value=("B", 150))
        routes = [
            Route("first", "m1", frozenset({"personal"}), 150, first),
            Route("second", "m2", frozenset({"personal"}), 150, second),
        ]
        with TemporaryDirectory() as directory:
            budget = Budget(Path(directory) / "db.sqlite")
            with self.assertRaises(ProviderUnavailable):
                compare(routes, budget, "private", "work", "confidentiel", ["first", "second"])
            first.assert_not_called()
            results = compare(routes, budget, "compare", "personal", "Bonjour", ["first", "second"], is_test=True)
            self.assertEqual(results[0]["reply"], "A")
            self.assertIn("error", results[1])
            second.assert_not_called()
