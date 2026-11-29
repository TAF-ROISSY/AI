"""Adaptateurs texte. Le routeur réserve les fonds avant d'appeler ces fonctions."""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from .routing import ProviderUnavailable
from .taf_ops import RejectRedirects


def transport(url, headers, payload):
    request = Request(url, json.dumps(payload).encode(), {**headers, "Content-Type": "application/json"})
    try:
        with build_opener(RejectRedirects()).open(request, timeout=25) as response:
            raw = response.read(2_000_001)
    except HTTPError as error:
        status = error.code
        error.close()
        if status == 429 or 500 <= status <= 599:
            raise ProviderUnavailable("Fournisseur temporairement indisponible") from None
        raise ValueError(f"Requête fournisseur refusée ({status})") from None
    except (URLError, TimeoutError):
        raise ProviderUnavailable("Fournisseur injoignable") from None
    if len(raw) > 2_000_000:
        raise ValueError("Réponse fournisseur trop volumineuse")
    try:
        return json.loads(raw)
    except ValueError:
        raise ValueError("Réponse fournisseur invalide") from None


def adapter(provider, load_key, price_usage, *, max_output=512, send=transport):
    if provider not in {"openai", "anthropic", "gemini"}:
        raise ValueError("Fournisseur inconnu")
    if type(max_output) is not int or not 1 <= max_output <= 4096:
        raise ValueError("Limite de sortie invalide")

    def invoke(model, text):
        if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", model):
            raise ValueError("Modèle fournisseur invalide")
        if not isinstance(text, str) or not 1 <= len(text) <= 16000:
            raise ValueError("Texte fournisseur invalide")
        key = load_key()
        if not isinstance(key, str) or not key or not key.isascii() or not key.isprintable() or " " in key:
            raise ValueError("Clé fournisseur indisponible")
        if provider == "openai":
            data = send("https://api.openai.com/v1/responses", {"Authorization": "Bearer " + key},
                        {"model": model, "input": text, "max_output_tokens": max_output, "store": False})
            parts = [part for item in data.get("output", []) if item.get("type") == "message"
                     for part in item.get("content", []) if part.get("type") == "output_text"]
        elif provider == "anthropic":
            data = send("https://api.anthropic.com/v1/messages",
                        {"Authorization": "Bearer " + key, "anthropic-version": "2026-10-21"},
                        {"model": model, "messages": [{"role": "user", "content": text}], "max_tokens": max_output})
            parts = [part for part in data.get("content", []) if part.get("type") == "text"]
        else:
            data = send(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                        {"x-goog-api-key": key},
                        {"contents": [{"parts": [{"text": text}]}],
                         "generationConfig": {"maxOutputTokens": max_output}})
            candidates = data.get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            parts = [part for part in parts if part.get("thought") is not True]
        reply = "\n".join(part["text"] for part in parts if isinstance(part.get("text"), str)).strip()
        usage = data.get("usageMetadata" if provider == "gemini" else "usage")
        if not reply or not isinstance(usage, dict) or not usage:
            raise ValueError("Réponse ou consommation fournisseur indisponible")
        return reply, price_usage(provider, model, usage)

    return invoke
