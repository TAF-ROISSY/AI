"""File d'actions avec approbation propriétaire et prise en charge unique."""

import json
import sqlite3
from contextlib import closing
from uuid import uuid4


class Approvals:
    def __init__(self, path, owner, registry):
        self.path, self.owner, self.registry = path, owner, registry
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS approval (
                    id TEXT PRIMARY KEY, operation TEXT NOT NULL, payload TEXT NOT NULL,
                    expires INTEGER NOT NULL, state TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS approval_reconciliation (
                    action_id TEXT PRIMARY KEY, evidence TEXT NOT NULL
                )
            """)

    def reconcile(self, claims, action_id, *, happened, evidence):
        """Enregistre une vérification humaine sans relancer l'opération."""
        self.owner.require(claims)
        if type(happened) is not bool or not isinstance(evidence, str) or not 1 <= len(evidence.strip()) <= 500:
            raise ValueError("Une vérification et sa référence sont requises")
        with closing(sqlite3.connect(self.path)) as db, db:
            state = "done" if happened else "not_executed"
            cursor = db.execute("UPDATE approval SET state=? WHERE id=? AND state='uncertain'",
                                (state, action_id))
            if cursor.rowcount != 1:
                return False
            db.execute("INSERT INTO approval_reconciliation VALUES (?,?)", (action_id, evidence.strip()))
        return True

    def propose(self, claims, operation, payload, expires, *, permissions):
        self.owner.require(claims)
        if operation not in self.registry.available(permissions):
            raise PermissionError("Opération non autorisée")
        if not isinstance(payload, dict) or type(expires) is not int:
            raise ValueError("Proposition invalide")
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        if len(encoded) > 16000:
            raise ValueError("Proposition trop volumineuse")
        action_id = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO approval VALUES (?, ?, ?, ?, 'pending')",
                       (action_id, operation, encoded, expires))
        return action_id

    def unresolved(self, claims, now):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT id, operation, expires, state FROM approval
                WHERE state IN ('running', 'uncertain') OR (state='pending' AND expires>?)
                ORDER BY rowid DESC LIMIT 25
            """, (now,)).fetchall()
        return [dict(row) for row in rows]

    def get(self, claims, action_id):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT operation,payload,expires,state FROM approval WHERE id = ?",
                             (action_id,)).fetchone()
        if row is None:
            return None
        operation, payload, expires, state = row
        return {"operation": operation, "payload": json.loads(payload), "expires": expires, "state": state}

    def approve(self, claims, action_id, now, *, permissions):
        action = self.get(claims, action_id)
        if not action or action["operation"] not in self.registry.available(permissions):
            raise PermissionError("Opération non autorisée")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                UPDATE approval SET state = 'running' WHERE id = ? AND state = 'pending' AND expires > ?
            """, (action_id, now))
            if cursor.rowcount != 1:
                raise ValueError("Approbation expirée ou déjà traitée")
        try:
            result = self.registry.invoke(action["operation"], action["payload"],
                                          actor=claims["sub"], permissions=permissions)
        except Exception:
            self._finish(action_id, "uncertain")
            raise
        self._finish(action_id, "done")
        return result

    def reject(self, claims, action_id):
        self.owner.require(claims)
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("UPDATE approval SET state='rejected' WHERE id=? AND state='pending'", (action_id,))
            return cursor.rowcount == 1

    def _finish(self, action_id, state):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE approval SET state=? WHERE id=? AND state='running'", (state, action_id))
