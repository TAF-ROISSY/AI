"""Mémoire textuelle locale. L'appelant détermine l'univers d'après la session autorisée."""

import sqlite3
from contextlib import closing


class Memory:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY,
                    realm TEXT NOT NULL CHECK (realm IN ('personal', 'work')),
                    body TEXT NOT NULL,
                    source TEXT NOT NULL,
                    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (realm, body, source)
                )
            """)

    @staticmethod
    def _check_realm(realm):
        if realm not in ("personal", "work"):
            raise ValueError("Univers de mémoire invalide")

    def remember(self, realm, body, source):
        self._check_realm(realm)
        body, source = body.strip(), source.strip()
        if not body or not source:
            raise ValueError("Texte et provenance requis")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT INTO memory (realm, body, source) VALUES (?, ?, ?)
                ON CONFLICT (realm, body, source) DO NOTHING
            """, (realm, body, source))
            return cursor.rowcount == 1

    def search(self, realm, query="", *, limit=20):
        self._check_realm(realm)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Limite de recherche invalide")
        with closing(sqlite3.connect(self.path)) as db:
            db.create_function("casefold", 1, str.casefold, deterministic=True)
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT id, body, source, saved_at FROM memory
                WHERE realm = ? AND instr(casefold(body), ?) > 0
                ORDER BY id DESC LIMIT ?
            """, (realm, query.strip().casefold(), limit))
            return [dict(row) for row in rows]

    def delete(self, realm, item_id):
        self._check_realm(realm)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("DELETE FROM memory WHERE realm = ? AND id = ?", (realm, item_id))
            return cursor.rowcount == 1
