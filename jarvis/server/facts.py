"""Rapprochement explicite de faits en conflit dans chaque univers de mémoire."""

import re
import sqlite3
from contextlib import closing


class Facts:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS remembered_fact (
                    id INTEGER PRIMARY KEY, realm TEXT NOT NULL, label TEXT NOT NULL,
                    value TEXT NOT NULL, state TEXT NOT NULL,
                    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS current_fact
                ON remembered_fact(realm,label) WHERE state='current'
            """)

    @staticmethod
    def _realm(realm):
        if realm not in {"personal", "work"}:
            raise ValueError("Univers de mémoire invalide")

    def declare(self, realm, label, value):
        self._realm(realm)
        if not isinstance(label, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", label.lower()):
            raise ValueError("Clé de fait invalide")
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 500:
            raise ValueError("Valeur de fait invalide")
        label, value = label.lower(), value.strip()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("""
                SELECT id,value,state FROM remembered_fact
                WHERE realm=? AND label=? AND state IN ('current','pending') ORDER BY id
            """, (realm, label)).fetchall()
            for identity, previous, state in rows:
                if previous.casefold() == value.casefold():
                    return identity, state
            state = "pending" if any(row[2] == "current" for row in rows) else "current"
            saved = db.execute("INSERT INTO remembered_fact (realm,label,value,state) VALUES (?,?,?,?)",
                               (realm, label, value, state)).lastrowid
        return saved, state

    def conflicts(self, realm):
        self._realm(realm)
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT p.id,p.label,c.value AS current,p.value AS proposed
                FROM remembered_fact p JOIN remembered_fact c ON c.realm=p.realm AND c.label=p.label
                WHERE p.realm=? AND p.state='pending' AND c.state='current'
                ORDER BY p.id LIMIT 25
            """, (realm,)).fetchall()
        return [dict(row) for row in rows]

    def resolve(self, realm, identity, *, accept):
        self._realm(realm)
        if type(accept) is not bool:
            raise ValueError("Décision de résolution invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            proposed = db.execute("SELECT label FROM remembered_fact WHERE realm=? AND id=? AND state='pending'",
                                  (realm, identity)).fetchone()
            if proposed is None:
                return False
            if accept:
                db.execute("UPDATE remembered_fact SET state='historical' WHERE realm=? AND label=? AND state='current'",
                           (realm, proposed[0]))
            db.execute("UPDATE remembered_fact SET state=? WHERE realm=? AND id=?",
                       ("current" if accept else "rejected", realm, identity))
        return True
