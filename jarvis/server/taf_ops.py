"""Accès métier sortant vers TAF OPS, réservé à la session du propriétaire."""

import json
import re
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class TafError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Ne jamais transmettre l'identifiant TAF à une destination redirigée.
        return None


IDENTIFIER = re.compile(r"[\w][\w .:@-]{0,119}")
MAX_BYTES = 8 * 1024 * 1024
ENTITIES = {
    "clients": "/clients", "cases": "/cases", "invoices": "/invoices",
    "documents": "/documents", "quotes": "/quotations", "tariffs": "/tariffs",
    "prospects": "/sales_prospects", "incidents": "/incidents",
    "transport_requests": "/transport-requests", "consignes": "/consignes",
    "prelevements": "/prelevements", "client_requests": "/client-requests",
}


def segment(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("Identifiant TAF OPS invalide")
    return quote(value, safe="")


class TafOps:
    def __init__(self, base_url, *, owner_issuer, owner_subject, token, audit, opener=None):
        origin = urlsplit(base_url)
        if (origin.scheme != "https" or not origin.hostname or origin.username is not None
                or origin.password is not None or origin.query or origin.fragment
                or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", origin.path)):
            raise ValueError("Adresse HTTPS de l’API TAF OPS invalide")
        if not owner_issuer or not owner_subject or not callable(token) or not callable(audit):
            raise ValueError("Identité du propriétaire, accès TAF et audit requis")
        self._base = base_url.rstrip("/")
        self._owner = owner_issuer, owner_subject
        self._token = token
        self._audit = audit
        self._opener = opener if opener is not None else build_opener(RejectRedirects())

    def read(self, identity, resource, *, reference=None, client_id=None, case_id=None, include_archived=False):
        """L'identité provient uniquement d'une session déjà vérifiée côté serveur."""
        if (identity.get("iss"), identity.get("sub")) != self._owner:
            self._audit("denied", None)
            raise PermissionError("Accès réservé au propriétaire de JARVIS")

        if resource == "receivables":
            path = "/finance/recovery"
            if reference is not None:
                path += "/clients/" + segment(reference)
        elif resource == "case_workspace":
            path = "/cases/" + segment(reference) + "/workspace"
        elif resource in {"litigations", "finance_stats"}:
            if reference is not None:
                raise ValueError("Référence non prise en charge pour cette liste")
            path = "/litigations" if resource == "litigations" else "/finance/stats"
        elif resource in ENTITIES:
            path = ENTITIES[resource]
            if reference is not None:
                path += "/" + segment(reference)
        else:
            raise ValueError("Ressource TAF OPS inconnue")

        query = {}
        if client_id is not None:
            if reference is not None or resource != "cases":
                raise ValueError("Filtre client indisponible pour cette opération")
            segment(client_id)
            query["client_id"] = client_id
        if case_id is not None:
            if reference is not None or resource not in {"invoices", "documents", "quotes", "incidents"}:
                raise ValueError("Filtre dossier indisponible pour cette opération")
            segment(case_id)
            query["case_id"] = case_id
        if include_archived:
            if resource != "cases" or reference is not None:
                raise ValueError("Filtre archives réservé à la liste des dossiers")
            query["include_archived"] = "true"
        url = self._base + path + ("?" + urlencode(query) if query else "")

        self._audit("requested", resource)
        try:
            result = self._get(url)
        except TafError:
            self._audit("failed", resource)
            raise
        self._audit("completed", resource)
        return result

    def _get(self, url):
        token = self._token()
        if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or " " in token:
            raise TafError(503, "Identité TAF OPS indisponible")
        request = Request(url, headers={"Accept": "application/json", "Authorization": "Bearer " + token},
                          method="GET")
        try:
            with self._opener.open(request, timeout=15) as response:
                if response.headers.get_content_type() != "application/json":
                    raise TafError(502, "Réponse TAF OPS inattendue")
                body = response.read(MAX_BYTES + 1)
        except HTTPError as error:
            status = error.code
            error.close()
            if status in {401, 403, 404, 429}:
                raise TafError(status, "Lecture refusée ou indisponible dans TAF OPS") from None
            raise TafError(502, "Réponse TAF OPS inattendue") from None
        except (TimeoutError, URLError, OSError):
            raise TafError(502, "TAF OPS injoignable") from None
        if len(body) > MAX_BYTES:
            raise TafError(502, "Réponse TAF OPS trop volumineuse. Affinez la recherche.")
        try:
            data = json.loads(body, parse_float=Decimal)
        except ValueError:
            raise TafError(502, "Réponse JSON TAF OPS invalide") from None
        if not isinstance(data, dict):
            raise TafError(502, "Format TAF OPS inattendu")
        return data
