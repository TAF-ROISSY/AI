"""Configuration facultative des appels IA payants de la recette."""

import json
import re
from decimal import Decimal, InvalidOperation, ROUND_CEILING

from .providers import adapter
from .routing import Route

KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}


CONNECTORS = {
    "openai": "openai.responses",
    "anthropic": "anthropic.messages",
    "gemini": "gemini.generate_content",
}


def price(input_rate, output_rate, provider, model, usage):
    fields = {
        "openai": ("input_tokens", "output_tokens"),
        "anthropic": ("input_tokens", "output_tokens"),
        "gemini": ("promptTokenCount", "candidatesTokenCount"),
    }[provider]
    counts = [usage.get(field) for field in fields]
    if provider == "gemini":
        counts.append(usage.get("thoughtsTokenCount", 0))
    if any(type(value) is not int or not 0 <= value <= 20_000_000 for value in counts):
        raise ValueError("Décompte fournisseur inconnu")
    if provider == "anthropic" and (usage.get("cache_creation_input_tokens") or usage.get("cache_read_input_tokens")):
        raise ValueError("Tarification de cache non configurée")
    euros = (counts[0] * input_rate + sum(counts[1:]) * output_rate) / Decimal(1_000_000)
    return int((euros * 100).to_integral_value(rounding=ROUND_CEILING))


def rate(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,8})?", value):
        raise ValueError("Tarif EUR par million de jetons invalide")
    try:
        return Decimal(value)
    except InvalidOperation:
        raise ValueError("Tarif invalide") from None


def configured_routes(config, *, make_adapter=adapter):
    if config.get("JARVIS_ENABLE_PAID_TESTS") != "1":
        return ()
    try:
        entries = json.loads(config.get("JARVIS_AI_ROUTES", "[]"))
    except ValueError:
        raise ValueError("Configuration JSON des fournisseurs invalide") from None
    if not isinstance(entries, list) or not 1 <= len(entries) <= 3:
        raise ValueError("Configurer entre un et trois fournisseurs IA")

    routes = []
    used = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Route IA invalide")
        provider, model = entry.get("provider"), entry.get("model")
        reserve = entry.get("reserve_cents")
        if (not isinstance(provider, str) or provider not in KEYS or provider in used
                or not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", model)
                or type(reserve) is not int or not 1 <= reserve <= 200):
            raise ValueError("Fournisseur, modèle ou réservation IA invalide")
        key_name = KEYS[provider]
        if not config.get(key_name):
            raise ValueError(f"Clé serveur absente pour {provider}")
        input_rate, output_rate = rate(entry.get("input_eur_per_million")), rate(entry.get("output_eur_per_million"))

        def charge(name, selected, usage, in_rate=input_rate, out_rate=output_rate):
            return price(in_rate, out_rate, name, selected, usage)

        invoke = make_adapter(provider, lambda key=key_name: config.get(key), charge,
                              max_output=entry.get("max_output", 512))
        routes.append(Route(provider, model, frozenset({"personal"}), reserve, invoke, connector=CONNECTORS[provider]))
        used.add(provider)
    return tuple(routes)
