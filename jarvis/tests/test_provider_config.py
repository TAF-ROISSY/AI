import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.budget import Budget, BudgetExceeded
from jarvis.server.provider_config import configured_routes, price
from jarvis.server.routing import complete


class ProviderConfigTest(unittest.TestCase):
    def test_off_by_default_and_closed_scope_before_paid_call(self):
        route = {"provider": "gemini", "model": "test-model", "reserve_cents": 200,
                 "input_eur_per_million": "1.00", "output_eur_per_million": "2"}
        config = {"JARVIS_ENABLE_PAID_TESTS": "1", "JARVIS_AI_ROUTES": json.dumps([route]),
                  "GEMINI_API_KEY": "fixture"}
        invocations = []

        def fake_adapter(provider, key, pricing, *, max_output):
            def call(model, prompt):
                invocations.append((model, prompt, key()))
                return "Réponse", pricing(provider, model, {"promptTokenCount": 2500,
                    "candidatesTokenCount": 2600, "thoughtsTokenCount": 50})
            return call

        self.assertEqual(configured_routes({**config, "JARVIS_ENABLE_PAID_TESTS": ""}), ())
        routes = configured_routes(config, make_adapter=fake_adapter)
        self.assertEqual(routes[0].realms, {"personal"})
        with TemporaryDirectory() as directory:
            budget = Budget(Path(directory) / "budget.db")
            self.assertEqual(complete(routes, budget, "id", "personal", "prompt", is_test=True)["reply"], "Réponse")
            self.assertEqual(budget.overview()["test_committed_cents"], 1)
            self.assertEqual(budget.overview()["by_connector"], [
                {"connector": "gemini.generate_content", "charged_cents": 1, "pending_cents": 0}
            ])
            with self.assertRaises(BudgetExceeded):
                complete(routes, budget, "next", "personal", "prompt", is_test=True)
        self.assertEqual(invocations, [("test-model", "prompt", "fixture")])

    def test_rejects_unknown_or_cached_usage(self):
        with self.assertRaises(ValueError):
            price(Decimal(1), Decimal(2), "openai", "m", {"input_tokens": 20})
        with self.assertRaises(ValueError):
            price(Decimal(1), Decimal(2), "anthropic", "m",
                  {"input_tokens": 20, "output_tokens": 1, "cache_read_input_tokens": 50})
