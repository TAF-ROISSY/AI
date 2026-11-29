"""Enrôlement et révocation des appareils autorisés par le propriétaire."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import closing


class Devices:
    def __init__(self, path, owner):
        self.path, self.owner = path, owner
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS device (
                    id TEXT PRIMARY KEY, label TEXT NOT NULL, digest TEXT NOT NULL,
                    expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0
                )
            """)

    @staticmethod
    def _digest(secret):
        return hashlib.sha256(secret.encode()).hexdigest()

    def enroll(self, claims, label, now):
        self.owner.require(claims)
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 100 or type(now) is not int:
            raise ValueError("Appareil invalide")
        identity, secret = secrets.token_hex(16), secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO device (id,label,digest,expires) VALUES (?,?,?,?)",
                       (identity, label.strip(), self._digest(secret), now + 30 * 86400))
        return identity + "." + secret

    def require(self, credential, now):
        if not isinstance(credential, str) or not re.fullmatch(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{43}", credential):
            raise PermissionError("Appareil non autorisé")
        identity, secret = credential.split(".")
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT digest FROM device WHERE id=? AND revoked=0 AND expires>?",
                             (identity, now)).fetchone()
        if not row or not hmac.compare_digest(row[0], self._digest(secret)):
            raise PermissionError("Appareil non autorisé")
        return identity

    def revoke(self, claims, identity):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE device SET revoked=1 WHERE id=? AND revoked=0", (identity,))
            return cursor.rowcount == 1
