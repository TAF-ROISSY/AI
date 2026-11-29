"""Historique de recette stocké sur le serveur local privé."""

import re
import secrets
import sqlite3
from contextlib import closing


def valid_session(session):
    return isinstance(session, str) and re.fullmatch(r"[0-9a-f]{32}", session) is not None


class Conversations:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS conversation_turn (
                    id INTEGER PRIMARY KEY, session TEXT NOT NULL, message TEXT NOT NULL, reply TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS conversation_session ON conversation_turn(session, id)")

    def record(self, session, message, reply):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not valid_session(session) or db.execute(
                "SELECT 1 FROM conversation_turn WHERE session = ? LIMIT 1", (session,)
            ).fetchone() is None:
                session = secrets.token_hex(16)
            db.execute("INSERT INTO conversation_turn (session, message, reply) VALUES (?, ?, ?)",
                       (session, message, reply))
        return session

    def history(self, session):
        if not valid_session(session):
            return []
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("""
                SELECT message, reply FROM conversation_turn WHERE session = ? ORDER BY id DESC LIMIT 25
            """, (session,)).fetchall()
        return [{"message": message, "reply": reply} for message, reply in reversed(rows)]

    def recent(self):
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("""
                SELECT session, substr(message, 1, 100) FROM conversation_turn
                WHERE id IN (SELECT MIN(id) FROM conversation_turn GROUP BY session
                             ORDER BY MAX(id) DESC LIMIT 25)
                ORDER BY (SELECT MAX(last.id) FROM conversation_turn AS last
                          WHERE last.session = conversation_turn.session) DESC
            """).fetchall()
        return [{"session_id": session, "title": title} for session, title in rows]

    def delete(self, session):
        if valid_session(session):
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("DELETE FROM conversation_turn WHERE session = ?", (session,))
