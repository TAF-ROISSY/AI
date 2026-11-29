"""Autorisation des opérations déclarées par les connecteurs JARVIS."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Operation:
    permission: str
    handler: Callable


class Connectors:
    def __init__(self, operations, audit, *, disabled=()):
        self._operations = dict(operations)
        self._audit = audit
        self._disabled = frozenset(disabled)

    def available(self, permissions):
        return sorted(name for name, operation in self._operations.items()
                      if name not in self._disabled and operation.permission in permissions)

    def invoke(self, name, payload, *, actor, permissions):
        operation = self._operations.get(name)
        if operation is None or name in self._disabled or operation.permission not in permissions:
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
