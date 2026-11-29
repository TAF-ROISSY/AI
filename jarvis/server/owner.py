"""Contrôle propriétaire appliqué après vérification de la session par le serveur."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Owner:
    issuer: str
    subject: str

    def __post_init__(self):
        if not all(isinstance(value, str) and value.strip() for value in (self.issuer, self.subject)):
            raise ValueError("Identité propriétaire requise")

    def require(self, verified_claims):
        if (not isinstance(verified_claims, Mapping)
                or verified_claims.get("iss") != self.issuer
                or verified_claims.get("sub") != self.subject):
            raise PermissionError("Accès réservé au propriétaire de JARVIS")

    def from_gateway(self, event, *, scope):
        """À utiliser uniquement sur la Lambda privée appelée par l'API HTTP autorisée."""
        if not isinstance(scope, str) or not scope:
            raise ValueError("Périmètre de session requis")
        try:
            jwt = event["requestContext"]["authorizer"]["jwt"]
            scopes = jwt["scopes"]
            claims = jwt["claims"]
        except (KeyError, TypeError):
            raise PermissionError("Session vérifiée requise") from None
        if not isinstance(scopes, list) or scope not in scopes:
            raise PermissionError("Périmètre de session insuffisant")
        self.require(claims)
        return claims
