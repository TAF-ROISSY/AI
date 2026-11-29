import io
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock

from jarvis.server.microsoft import Microsoft
from jarvis.server.owner import Owner


class MicrosoftTest(unittest.TestCase):
    def test_owner_and_fixed_graph_reads(self):
        token, network = Mock(return_value="test-token"), Mock()
        microsoft = Microsoft(Owner("issuer", "me"), token, opener=network)
        with self.assertRaises(PermissionError):
            microsoft.inbox({"iss": "issuer", "sub": "other"})
        token.assert_not_called()
        claims = {"iss": "issuer", "sub": "me"}
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            microsoft.calendar(claims, now, now)
        network.open.return_value = io.BytesIO(b'{"value":[{"id":"M1"}],"@odata.nextLink":"unused"}')
        self.assertEqual(microsoft.tasks(claims, "list="), {"items": [{"id": "M1"}], "truncated": True})
        request = network.open.call_args.args[0]
        self.assertTrue(request.full_url.startswith("https://graph.microsoft.com/v1.0/me/todo/lists/list%3D/tasks?"))
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
