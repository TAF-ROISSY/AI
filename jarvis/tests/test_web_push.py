import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from jarvis.server.owner import Owner
from jarvis.server.web_push import PushInbox


class WebPushTest(unittest.TestCase):
    def test_urgent_only_deduplicated_generic_delivery_and_expired_subscription(self):
        with TemporaryDirectory() as directory:
            claims = {"iss": "issuer", "sub": "me"}
            path, sender = Path(directory) / "db", Mock(return_value=201)
            owner = Owner("issuer", "me")
            push = PushInbox(path, owner, {"push.example.test"}, sender)
            subscription = {"endpoint": "https://push.example.test/one",
                            "keys": {"auth": "a" * 22, "p256dh": "b" * 87}}
            with self.assertRaises(PermissionError):
                push.subscribe({}, subscription)
            with self.assertRaises(ValueError):
                push.subscribe(claims, {**subscription, "endpoint": "https://elsewhere.test/one"})
            push.subscribe(claims, subscription)
            now = int(datetime(2026, 11, 29, 12, tzinfo=ZoneInfo("Europe/Paris")).timestamp())
            alert = {"id": "first", "priority": 1, "finished": now, "detail": "Privé"}
            self.assertEqual(push.deliver([alert, {**alert, "id": "ordinary", "priority": 2}], now), 1)
            sender.assert_called_once_with(subscription, "jarvis-urgent")
            restarted = PushInbox(path, owner, {"push.example.test"}, sender)
            self.assertEqual(restarted.deliver([alert], now), 0)
            sender.return_value = 410
            self.assertEqual(restarted.deliver([{**alert, "id": "second"}], now), 0)
            self.assertEqual(restarted.deliver([{**alert, "id": "third"}], now), 0)
            self.assertEqual(sender.call_count, 2)

    def test_no_delivery_at_night_and_unsubscribe(self):
        with TemporaryDirectory() as directory:
            owner, sender = Owner("issuer", "me"), Mock(return_value=201)
            claims = {"iss": "issuer", "sub": "me"}
            push = PushInbox(Path(directory) / "db", owner, {"push.example.test"}, sender)
            endpoint = "https://push.example.test/endpoint"
            push.subscribe(claims, {"endpoint": endpoint, "keys": {"auth": "a" * 22, "p256dh": "b" * 87}})
            paris = ZoneInfo("Europe/Paris")
            night = int(datetime(2026, 11, 29, 6, tzinfo=paris).timestamp())
            alert = {"id": "night", "priority": 1, "finished": night}
            self.assertEqual(push.deliver([alert], night), 0)
            sender.assert_not_called()
            push.unsubscribe(claims, endpoint)
            self.assertEqual(push.deliver([{**alert, "finished": night + 3600}], night + 3600), 0)
            sender.assert_not_called()

    def test_transport_is_opt_in_by_default(self):
        from jarvis.server.web_push import configured_push

        self.assertEqual(configured_push(None, Owner("issuer", "me"), {}), (None, None))
        with self.assertRaises(ValueError):
            configured_push(None, Owner("issuer", "me"), {"JARVIS_PUSH_PUBLIC_KEY": "invalid"})

    def test_optional_transport_encrypts_payload_and_never_follows_redirects(self):
        from base64 import urlsafe_b64encode
        from unittest.mock import patch

        try:
            import http_ece
            import requests
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric import ec
            from py_vapid import Vapid
        except ImportError:
            self.skipTest("dépendances Web Push optionnelles absentes")
        from jarvis.server.web_push import encrypted_sender

        browser = ec.generate_private_key(ec.SECP256R1())
        public = browser.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        encode = lambda value: urlsafe_b64encode(value).decode().rstrip("=")
        auth = b"0123456789abcdef"
        subscription = {"endpoint": "https://push.example.test/endpoint",
                        "keys": {"auth": encode(auth), "p256dh": encode(public)}}
        server = Vapid()
        server.generate_keys()
        response = requests.Response()
        response.status_code = 201
        response._content = b""
        with patch.object(requests.Session, "post", return_value=response) as network:
            self.assertEqual(encrypted_sender(server, "mailto:owner@example.test")(subscription, "jarvis-urgent"), 201)
        _, kwargs = network.call_args
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(http_ece.decrypt(kwargs["data"], private_key=browser, auth_secret=auth,
                                          version="aes128gcm"), b"jarvis-urgent")
