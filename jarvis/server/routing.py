"""Routage de modèles configurés, avec réservation du coût avant chaque tentative."""

from dataclasses import dataclass
from typing import Callable, FrozenSet


class ProviderUnavailable(Exception):
    """Indisponibilité temporaire. La facturation de la tentative peut rester inconnue."""


@dataclass(frozen=True)
class Route:
    provider: str
    model: str
    realms: FrozenSet[str]
    maximum_cents: int
    invoke: Callable


def complete(routes, budget, request_id, realm, text, *, provider=None, is_test=False):
    """Essayez les routes autorisées dans leur ordre de priorité."""
    for index, route in enumerate(routes):
        if realm not in route.realms or (provider and route.provider != provider):
            continue
        attempt = f"{request_id}:{index}"
        if not budget.reserve(attempt, route.maximum_cents, is_test=is_test, provider=route.provider, model=route.model):
            raise ValueError("Tentative déjà enregistrée")
        try:
            reply, charged = route.invoke(route.model, text)
        except ProviderUnavailable:
            continue
        within_reservation = budget.settle(attempt, charged)
        return {
            "reply": reply,
            "provider": route.provider,
            "model": route.model,
            "within_reservation": within_reservation,
        }
    raise ProviderUnavailable("Aucune route autorisée disponible")


def compare(routes, budget, request_id, realm, text, providers, *, is_test=False):
    """Compare deux fournisseurs explicitement choisis sans élargir leur périmètre."""
    names = tuple(providers)
    if len(names) != 2 or len(set(names)) != 2:
        raise ValueError("Deux fournisseurs distincts requis")
    choices = [
        next((route for route in routes if route.provider == name and realm in route.realms), None)
        for name in names
    ]
    if None in choices:
        raise ProviderUnavailable("Fournisseur absent de ce périmètre")
    from .budget import BudgetExceeded
    results = []
    for index, route in enumerate(choices):
        try:
            result = complete([route], budget, f"{request_id}:compare:{index}",
                              realm, text, is_test=is_test)
        except (BudgetExceeded, ProviderUnavailable) as error:
            if not results:
                raise
            results.append({"provider": route.provider, "error": str(error)})
            break
        results.append(result)
        if not result["within_reservation"]:
            break
    return results
