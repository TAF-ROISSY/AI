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
            db.execute("""
                CREATE TABLE IF NOT EXISTS owner_session (
                    digest TEXT PRIMARY KEY, expires INTEGER NOT NULL
                )
            """)

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    def issue(self, now):
        token = secrets.token_urlsafe(32)
        expires = now + SESSION_LIFETIME
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM owner_session WHERE expires<=?", (now,))
            db.execute("INSERT INTO owner_session VALUES (?,?)", (self.digest(token), expires))
        return token, expires

    def valid(self, token, now):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            return False
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT 1 FROM owner_session WHERE digest=? AND expires>?",
                              (self.digest(token), now)).fetchone() is not None

    def revoke(self, token):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            return False
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("DELETE FROM owner_session WHERE digest=?", (self.digest(token),)).rowcount == 1
