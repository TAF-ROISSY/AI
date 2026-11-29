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
