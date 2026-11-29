"""Enrôlement et révocation des appareils autorisés par le propriétaire."""

import hashlib
import hmac
import json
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

            db.execute("""
                CREATE TABLE IF NOT EXISTS device_job (
                    id TEXT PRIMARY KEY, device_id TEXT NOT NULL, expires INTEGER NOT NULL,
                    state TEXT NOT NULL, result TEXT
                )
            """)

    def request_diagnostic(self, claims, device, now):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""
                SELECT id FROM device WHERE id=? AND revoked=0 AND expires>?
                    AND (SELECT stopped FROM device_control WHERE id=1)=0
            """, (device, now)).fetchone()
            if not row:
                raise PermissionError("Appareil indisponible")
            existing = db.execute("""
                SELECT id FROM device_job WHERE device_id=? AND expires>? AND state IN ('pending','running')
                ORDER BY rowid DESC LIMIT 1
            """, (device, now)).fetchone()
            if existing:
                return existing[0]
            identity = secrets.token_hex(16)
            db.execute("INSERT INTO device_job VALUES (?,?,?,'pending',NULL)", (identity, device, now + 300))
            return identity

    def claim_diagnostic(self, credential, now):
        device = self.require(credential, now)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            pending = db.execute("""
                SELECT job.id FROM device_job AS job JOIN device ON device.id=job.device_id
                WHERE job.device_id=? AND job.expires>? AND job.state='pending'
                  AND device.revoked=0 AND device.expires>?
                  AND (SELECT stopped FROM device_control WHERE id=1)=0
                ORDER BY job.rowid LIMIT 1
            """, (device, now, now)).fetchone()
            if not pending:
                return None
            identity = pending[0]
            db.execute("UPDATE device_job SET state='running' WHERE id=?", (identity,))
        return {"id": identity, "operation": "system_info"}

    @staticmethod
    def validate_status(status):
        if (not isinstance(status, dict) or set(status) != {"system", "architecture"}
                or any(not isinstance(value, str) or not 1 <= len(value) <= 40
                       for value in status.values())):
            raise ValueError("Diagnostic invalide")

    def complete_diagnostic(self, credential, identity, status, now):
        device = self.require(credential, now)
        self.validate_status(status)
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""
                UPDATE device_job SET state='done',result=?
                WHERE id=? AND device_id=? AND expires>? AND state='running'
                  AND EXISTS(SELECT 1 FROM device WHERE id=? AND revoked=0 AND expires>?)
                  AND (SELECT stopped FROM device_control WHERE id=1)=0
            """, (json.dumps(status), identity, device, now, device, now))
            if result.rowcount != 1:
                raise PermissionError("Demande de diagnostic indisponible")

    def diagnostic(self, claims, identity, now):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT state,result,expires FROM device_job WHERE id=?", (identity,)).fetchone()
        if not row:
            return None
        state, result, expires = row
        if state != "done" and expires <= now:
            state = "expired"
        return {"state": state, "result": json.loads(result) if result is not None else None}

    def report(self, credential, now, status):
        identity = self.require(credential, now)
        self.validate_status(status)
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
