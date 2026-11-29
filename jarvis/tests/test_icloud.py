import unittest
from unittest.mock import MagicMock, Mock

from jarvis.server.icloud import ICloudMail
from jarvis.server.owner import Owner


class ICloudTest(unittest.TestCase):
    def test_owner_reads_unseen_headers_without_marking_read(self):
        credentials = Mock(return_value=("fixture", "app-password"))
        connection = MagicMock()
        mailbox = connection.return_value.__enter__.return_value
        mailbox.select.return_value = ("OK", [])
        mailbox.uid.side_effect = [("OK", [b"10 11"]), ("OK", [(b"fixture", b"Subject: Essai\r\n\r\n")])]
        account = ICloudMail(Owner("issuer", "me"), credentials, connect=connection)
        with self.assertRaises(PermissionError):
            account.unread({"iss": "issuer", "sub": "other"})
        credentials.assert_not_called()
        result = account.unread({"iss": "issuer", "sub": "me"}, limit=1)
        self.assertEqual(result["items"][0]["subject"], "Essai")
        self.assertTrue(result["truncated"])
        mailbox.select.assert_called_once_with("INBOX", readonly=True)
        mailbox.uid.assert_called_with("FETCH", b"11", "(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE)])")
