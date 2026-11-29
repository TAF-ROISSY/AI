import unittest
from unittest.mock import Mock

from jarvis.server.providers import adapter


class ProviderTest(unittest.TestCase):
    def test_all_three_contracts(self):
        samples = {
            "openai": ("api.openai.com/v1/responses", "usage",
                       {"output": [{"type": "message", "content": [{"type": "output_text", "text": "Réponse"}]}]}),
            "anthropic": ("api.anthropic.com/v1/messages", "usage",
                          {"content": [{"type": "text", "text": "Réponse"}]}),
            "gemini": ("generativelanguage.googleapis.com/v1beta/models/model-test:generateContent", "usageMetadata",
                       {"candidates": [{"content": {"parts": [{"thought": True, "text": "interne"}, {"text": "Réponse"}]}}]}),
        }
        for provider, (endpoint, usage_field, payload) in samples.items():
            with self.subTest(provider=provider):
                usage = {"test": 3}
                send = Mock(return_value={**payload, usage_field: usage})
                price = Mock(return_value=1)
                call = adapter(provider, lambda: "test-key", price, send=send)
                self.assertEqual(call("model-test", "Bonjour"), ("Réponse", 1))
                self.assertEqual(send.call_args.args[0], "https://" + endpoint)
                price.assert_called_once_with(provider, "model-test", usage)

    def test_no_price_when_usage_is_absent(self):
        price = Mock()
        call = adapter("openai", lambda: "test-key", price, send=lambda *_: {})
        with self.assertRaises(ValueError):
            call("model-test", "Bonjour")
        price.assert_not_called()
