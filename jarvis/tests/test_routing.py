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
            Route("first", "one", frozenset({"work"}), 100, unavailable, connector="fixture.one"),
            Route("second", "two", frozenset({"work"}), 100, available, connector="fixture.two"),
        ]
        with TemporaryDirectory() as directory:
            budget = Budget(Path(directory) / "budget.sqlite")
            result = complete(routes, budget, "request", "work", "bonjour", is_test=True)
            self.assertEqual(result["reply"], "BONJOUR")
            self.assertEqual(result["provider"], "second")
            self.assertEqual(calls, ["one", "two"])
            self.assertEqual(budget.overview()["by_connector"], [
                {"connector": "fixture.one", "charged_cents": 0, "pending_cents": 100},
                {"connector": "fixture.two", "charged_cents": 50, "pending_cents": 0},
            ])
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

    def test_collaboration_sends_bounded_draft_and_books_both_attempts(self):
        from unittest.mock import Mock
        from jarvis.server.routing import collaborate

        initial = Mock(return_value=("Réponse initiale", 10))
        reviewer = Mock(return_value=("Réponse vérifiée", 12))
        routes = [
            Route("first", "m1", frozenset({"personal"}), 50, initial),
            Route("second", "m2", frozenset({"personal"}), 50, reviewer),
        ]
        with TemporaryDirectory() as directory:
            budget = Budget(Path(directory) / "db.sqlite")
            result = collaborate(routes, budget, "collab", "personal", "Question", ["first", "second"], is_test=True)
            self.assertTrue(result["reviewed"])
            self.assertEqual(result["reply"], "Réponse vérifiée")
            self.assertIn('"brouillon": "Réponse initiale"', reviewer.call_args.args[1])
            self.assertEqual(budget.overview()["test_remaining_cents"], 178)
