import io
import unittest
from decimal import Decimal
from email.message import Message
from urllib.error import HTTPError
from unittest.mock import Mock

from jarvis.server.taf_ops import RejectRedirects, TafError, TafOps


OWNER = {"iss": "https://identity.example.test", "sub": "owner"}


class Response(io.BytesIO):
    def __init__(self, body, content_type="application/json"):
        super().__init__(body)
        self.headers = Message()
        self.headers["Content-Type"] = content_type


class TafOpsTest(unittest.TestCase):
    def setUp(self):
        self.audit = Mock()
        self.token = Mock(return_value="test-token")
        self.http = Mock()
        self.client = TafOps("https://taf.example.test/staging", owner_issuer=OWNER["iss"],
                             owner_subject=OWNER["sub"], token=self.token, audit=self.audit,
                             opener=self.http)

    def test_owner_only_before_reading_token(self):
        for identity in ({"iss": OWNER["iss"], "sub": "other"}, {**OWNER, "iss": "other"}, {}, None):
            with self.assertRaises(PermissionError):
                self.client.read(identity, "clients")
        self.token.assert_not_called()
        self.http.open.assert_not_called()

    def test_routes_through_existing_api_and_preserves_decimals(self):
        self.http.open.return_value = Response(b'{"items":[{"amount":12.30}]}')
        result = self.client.read(OWNER, "invoices", case_id="DOS 1")
        request = self.http.open.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, "https://taf.example.test/staging/invoices?case_id=DOS+1")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
        self.assertEqual(str(result["items"][0]["amount"]), str(Decimal("12.30")))
        self.audit.assert_called_with("completed", "invoices")

    def test_receivables_client_code_is_encoded(self):
        self.http.open.return_value = Response(b"{}")
        self.client.read(OWNER, "receivables", reference="TAF 100")
        self.assertTrue(self.http.open.call_args.args[0].full_url.endswith("/finance/recovery/clients/TAF%20100"))

    def test_rejects_arbitrary_paths_and_unsupported_filters(self):
        for resource, filters in [
            ("cases", {"reference": "../secret"}), ("https://example.test", {}),
            ("invoices", {"client_id": "C1"}), ("documents", {"include_archived": True}),
        ]:
            with self.assertRaises(ValueError):
                self.client.read(OWNER, resource, **filters)
        self.http.open.assert_not_called()

    def test_upstream_error_does_not_leak_body(self):
        self.http.open.side_effect = HTTPError("https://taf.example.test", 403, "no", {}, io.BytesIO("privé".encode()))
        with self.assertRaises(TafError) as raised:
            self.client.read(OWNER, "clients")
        self.assertEqual(raised.exception.status, 403)
        self.assertNotIn("privé", str(raised.exception))
        self.audit.assert_called_with("failed", "clients")

    def test_production_redirect_handler_declines_redirects(self):
        self.assertIsNone(RejectRedirects().redirect_request(None, None, 302, "", {}, "https://other.test"))

    def test_extended_business_routes_and_workspace_scope(self):
        routes = [
            ("case_workspace", "DOS 1", "/cases/DOS%201/workspace"),
            ("litigations", None, "/litigations"),
            ("finance_stats", None, "/finance/stats"),
            ("consignes", None, "/consignes"),
        ]
        for resource, reference, path in routes:
            with self.subTest(resource=resource):
                self.http.open.return_value = Response(b"{}")
                self.client.read(OWNER, resource, reference=reference)
                self.assertTrue(self.http.open.call_args.args[0].full_url.endswith(path))
        with self.assertRaises(ValueError):
            self.client.read(OWNER, "case_workspace")

    def test_download_uses_pinned_storage_without_taf_authorization(self):
        self.client = TafOps("https://taf.example.test", owner_issuer=OWNER["iss"], owner_subject=OWNER["sub"],
                             token=self.token, audit=self.audit, opener=self.http,
                             document_hosts={"bucket.example.test"})
        self.http.open.side_effect = [
            Response(b'{"case_id":"C1","key":"cases/C1/doc.pdf","name":"doc.pdf"}'),
            Response(b'{"download_url":"https://bucket.example.test/doc?signature=mock"}'),
            Response(b"PDF", "application/pdf"),
        ]
        self.assertEqual(self.client.document(OWNER, "D1"), b"PDF")
        metadata, signer, storage = [call.args[0] for call in self.http.open.call_args_list]
        self.assertEqual(signer.get_method(), "POST")
        self.assertTrue(signer.full_url.endswith("/documents/download-url"))
        self.assertEqual(metadata.get_header("Authorization"), "Bearer test-token")
        self.assertIsNone(storage.get_header("Authorization"))

    def test_recovery_history_and_aging_use_existing_get_endpoints(self):
        for resource, reference, expected in (
            ("receivables_history", None, "/finance/recovery/gl-history"),
            ("receivables_aging", "31-60", "/finance/recovery/aging/31-60"),
        ):
            self.http.open.return_value = Response(b"{}")
            self.client.read(OWNER, resource, reference=reference)
            request = self.http.open.call_args.args[0]
            self.assertEqual(request.get_method(), "GET")
            self.assertTrue(request.full_url.endswith(expected))
