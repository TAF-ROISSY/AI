"""Autorisation des opérations déclarées par les connecteurs JARVIS."""

from contextlib import closing
from dataclasses import dataclass
import sqlite3
from typing import Callable


class ConnectorPolicy:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS connector_disabled (operation TEXT PRIMARY KEY)")

    def disabled(self):
        with closing(sqlite3.connect(self.path)) as db:
            return {operation for (operation,) in db.execute("SELECT operation FROM connector_disabled")}

    def set_enabled(self, operation, enabled):
        with closing(sqlite3.connect(self.path)) as db, db:
            if enabled:
                db.execute("DELETE FROM connector_disabled WHERE operation=?", (operation,))
            else:
                db.execute("INSERT OR IGNORE INTO connector_disabled VALUES (?)", (operation,))


@dataclass(frozen=True)
class Operation:
    permission: str
    handler: Callable


class Connectors:
    def __init__(self, operations, audit, *, disabled=(), policy=None):
        self._operations = dict(operations)
        self._audit = audit
        self._disabled = frozenset(disabled)
        self._policy = policy

    def _disabled_now(self):
        return self._disabled if self._policy is None else self._disabled | self._policy.disabled()

    def available(self, permissions):
        disabled = self._disabled_now()
        return sorted(name for name, operation in self._operations.items()
                      if name not in disabled and operation.permission in permissions)

    def invoke(self, name, payload, *, actor, permissions):
        operation = self._operations.get(name)
        if operation is None or name in self._disabled_now() or operation.permission not in permissions:
            self._audit(actor, name, "denied")
            raise PermissionError("Opération non autorisée")

        # Écrire la décision avant toute exécution. Les paramètres peuvent contenir des secrets.
        self._audit(actor, name, "authorized")
        try:
            result = operation.handler(payload)
        except Exception:
            self._audit(actor, name, "failed")
            raise
        self._audit(actor, name, "completed")
        return result
