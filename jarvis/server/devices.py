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

            db.execute("CREATE TABLE IF NOT EXISTS device_control (id INTEGER PRIMARY KEY, stopped INTEGER NOT NULL)")
            db.execute("INSERT INTO device_control VALUES (1,0) ON CONFLICT (id) DO NOTHING")

            db.execute("""
                CREATE TABLE IF NOT EXISTS device_status (
                    id TEXT PRIMARY KEY, system TEXT NOT NULL, architecture TEXT NOT NULL,
                    seen_at INTEGER NOT NULL
                )
            """)

    def report(self, credential, now, status):
        identity = self.require(credential, now)
        if (not isinstance(status, dict) or set(status) != {"system", "architecture"}
                or any(not isinstance(value, str) or not 1 <= len(value) <= 40
                       for value in status.values())):
            raise ValueError("Diagnostic invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT INTO device_status(id,system,architecture,seen_at)
                SELECT id,?,?,? FROM device WHERE id=? AND revoked=0 AND expires>?
                    AND (SELECT stopped FROM device_control WHERE id=1)=0
                ON CONFLICT(id) DO UPDATE SET system=excluded.system,
                    architecture=excluded.architecture, seen_at=excluded.seen_at
            """, (status["system"], status["architecture"], now, identity, now))
            if cursor.rowcount != 1:
                raise PermissionError("Appareil non autorisé")
        return identity

    def statuses(self, claims, now):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT device.id,label,expires,revoked,system,architecture,seen_at
                FROM device LEFT JOIN device_status USING(id)
                ORDER BY device.rowid DESC LIMIT 25
            """).fetchall()
        return [{**dict(row), "active": row["revoked"] == 0 and row["expires"] > now} for row in rows]

    def stop(self, claims):
        """Bloque les accès futurs. Les jetons existants sont révoqués."""
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE device_control SET stopped=1 WHERE id=1")
            db.execute("UPDATE device SET revoked=1 WHERE revoked=0")

    def resume(self, claims):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE device_control SET stopped=0 WHERE id=1")

    @staticmethod
    def _digest(secret):
        return hashlib.sha256(secret.encode()).hexdigest()

    def enroll(self, claims, label, now):
        self.owner.require(claims)
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 100 or type(now) is not int:
            raise ValueError("Appareil invalide")
        identity, secret = secrets.token_hex(16), secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT INTO device (id,label,digest,expires)
                SELECT ?,?,?,? WHERE (SELECT stopped FROM device_control WHERE id=1)=0
            """, (identity, label.strip(), self._digest(secret), now + 30 * 86400))
            if cursor.rowcount != 1:
                raise PermissionError("Appareils suspendus")
        return identity + "." + secret

    def require(self, credential, now):
        if not isinstance(credential, str) or not re.fullmatch(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{43}", credential):
            raise PermissionError("Appareil non autorisé")
        identity, secret = credential.split(".")
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT digest FROM device WHERE id=? AND revoked=0 AND expires>? AND (SELECT stopped FROM device_control WHERE id=1)=0",
                             (identity, now)).fetchone()
        if not row or not hmac.compare_digest(row[0], self._digest(secret)):
            raise PermissionError("Appareil non autorisé")
        return identity

    def revoke(self, claims, identity):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE device SET revoked=1 WHERE id=? AND revoked=0", (identity,))
            return cursor.rowcount == 1
