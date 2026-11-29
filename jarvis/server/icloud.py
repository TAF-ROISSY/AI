"""Lecture des en-têtes iCloud Mail pour le propriétaire."""

import imaplib
import ssl
from email import policy
from email.parser import BytesHeaderParser


class ICloudMail:
    def __init__(self, owner, credentials, *, connect=imaplib.IMAP4_SSL):
        self._owner = owner
        self._credentials = credentials
        self._connect = connect

    def unread(self, claims, *, limit=10):
        self._owner.require(claims)
        if type(limit) is not int or not 1 <= limit <= 25:
            raise ValueError("Limite de lecture invalide")
        username, password = self._credentials()
        if not username or not password:
            raise RuntimeError("Compte iCloud à configurer")
        try:
            with self._connect("imap.mail.me.com", 993, ssl_context=ssl.create_default_context(), timeout=15) as client:
                client.login(username, password)
                if client.select("INBOX", readonly=True)[0] != "OK":
                    raise RuntimeError("Boîte iCloud indisponible")
                state, values = client.uid("SEARCH", None, "UNSEEN")
                if state != "OK":
                    raise RuntimeError("Recherche iCloud indisponible")
                ids = [value for value in (values[0] or b"").split() if value.isdigit()] if values else []
                messages = []
                for uid in reversed(ids[-limit:]):
                    status, response = client.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE)])")
                    content = next((part[1] for part in response if isinstance(part, tuple)), b"")
                    if status != "OK" or not content:
                        continue
                    header = BytesHeaderParser(policy=policy.default).parsebytes(content)
                    messages.append({"uid": uid.decode(), "subject": str(header.get("Subject", ""))[:500],
                                     "date": str(header.get("Date", ""))[:100]})
        except (imaplib.IMAP4.error, OSError):
            raise RuntimeError("Lecture iCloud indisponible") from None
        return {"items": messages, "truncated": len(ids) > limit}
