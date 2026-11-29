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
