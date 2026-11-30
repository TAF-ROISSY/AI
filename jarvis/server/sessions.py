"""Sessions de recette uniques et révocables, stockées sous forme d'empreinte."""

import hashlib
import re
import secrets
import sqlite3
from contextlib import closing

SESSION_LIFETIME = 900
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


class Sessions:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS owner_session (
                    digest TEXT PRIMARY KEY, expires INTEGER NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS mission_connector_session (
                    digest TEXT PRIMARY KEY, expires INTEGER NOT NULL
                )
            """)

            columns = {row[1] for row in db.execute("PRAGMA table_info(mission_connector_session)")}
            if "reference" not in columns:
                db.execute("ALTER TABLE mission_connector_session ADD COLUMN reference TEXT")
                db.execute("UPDATE mission_connector_session SET reference=lower(hex(randomblob(16)))")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS mission_connector_reference ON mission_connector_session(reference)")

    @staticmethod
    def _table(scope):
        if scope == "owner":
            return "owner_session"
        if scope == "missions:read":
            return "mission_connector_session"
        raise ValueError("Périmètre de session inconnu")

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    @classmethod
    def connector_reference(cls, token):
        return hashlib.sha256(("connector-reference:" + cls.digest(token)).encode()).hexdigest()[:32]

    def issue(self, now, *, scope="owner"):
        table = self._table(scope)
        token = secrets.token_urlsafe(32)
        expires = now + SESSION_LIFETIME
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(f"DELETE FROM {table} WHERE expires<=?", (now,))
            if scope == "missions:read":
                db.execute(f"INSERT INTO {table} (digest,expires,reference) VALUES (?,?,?)",
                           (self.digest(token), expires, self.connector_reference(token)))
            else:
                db.execute(f"INSERT INTO {table} (digest,expires) VALUES (?,?)", (self.digest(token), expires))
        return token, expires

    def valid(self, token, now, *, scope="owner"):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            return False
        table = self._table(scope)
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(f"SELECT 1 FROM {table} WHERE digest=? AND expires>?",
                              (self.digest(token), now)).fetchone() is not None

    def connector_sessions(self, now):
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("""
                SELECT reference, expires FROM mission_connector_session WHERE expires>?
                ORDER BY expires DESC, rowid DESC LIMIT 25
            """, (now,)).fetchall()
        return [{"reference": reference, "expires": expires} for reference, expires in rows]

    def revoke_connector(self, reference):
        if not isinstance(reference, str) or not re.fullmatch(r"[a-f0-9]{32}", reference):
            raise ValueError("Référence de session invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("DELETE FROM mission_connector_session WHERE reference=?", (reference,)).rowcount == 1

    def revoke(self, token):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            return False
        with closing(sqlite3.connect(self.path)) as db, db:
            digest = self.digest(token)
            owner = db.execute("DELETE FROM owner_session WHERE digest=?", (digest,)).rowcount
            connector = db.execute("DELETE FROM mission_connector_session WHERE digest=?", (digest,)).rowcount
            return bool(owner or connector)
