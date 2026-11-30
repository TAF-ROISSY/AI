import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.sessions import SESSION_LIFETIME, Sessions


class OwnerSessionTest(unittest.TestCase):
    def test_session_expires_and_database_never_contains_the_token(self):
        with TemporaryDirectory() as directory:
            db = Path(directory) / "state.db"
            sessions = Sessions(db)
            token, expires = sessions.issue(100)
            self.assertEqual(expires, 100 + SESSION_LIFETIME)
            self.assertNotIn(token.encode(), db.read_bytes())
            self.assertTrue(Sessions(db).valid(token, expires - 1))
            self.assertFalse(sessions.valid(token, expires))
            self.assertTrue(sessions.revoke(token))
            self.assertFalse(sessions.valid(token, 101))

    def test_scoped_tokens_are_invisible_to_legacy_owner_lookup(self):
        import sqlite3

        with TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.db"
            with sqlite3.connect(database) as db:
                db.execute("CREATE TABLE owner_session (digest TEXT PRIMARY KEY, expires INTEGER NOT NULL)")
                previous = "A" * 43
                db.execute("INSERT INTO owner_session VALUES (?, ?)", (Sessions.digest(previous), 300))
            sessions = Sessions(database)
            scoped, expires = sessions.issue(100, scope="missions:read")
            self.assertTrue(sessions.valid(previous, 101))
            self.assertFalse(sessions.valid(scoped, 101))
            self.assertTrue(sessions.valid(scoped, 101, scope="missions:read"))
            self.assertFalse(sessions.valid(scoped, expires, scope="missions:read"))
            with sqlite3.connect(database) as db:
                self.assertIsNone(db.execute("SELECT 1 FROM owner_session WHERE digest=?",
                                             (Sessions.digest(scoped),)).fetchone())
