"""Adaptateur de recherche vers une instance Ollama de boucle locale."""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

from .taf_ops import RejectRedirects


class LocalEmbeddings:
    def __init__(self, model, port=11434, *, opener=None):
        if (not isinstance(model, str) or not re.fullmatch(r"[a-zA-Z0-9._:-]{1,120}", model)
                or "cloud" in model.lower() or type(port) is not int or not 1 <= port <= 65535):
            raise ValueError("Modèle local ou port invalide")
        self.model = model
        self.endpoint = f"http://127.0.0.1:{port}/api/embed"
        self.opener = opener if opener is not None else build_opener(ProxyHandler({}), RejectRedirects())

    def batch(self, texts):
        if not isinstance(texts, list) or not 1 <= len(texts) <= 16 or any(
            not isinstance(text, str) or not text.strip() or len(text) > 20000 for text in texts
        ):
            raise ValueError("Lot de textes invalide")
        request = Request(self.endpoint, method="POST",
                          headers={"Content-Type": "application/json"},
                          data=json.dumps({"model": self.model, "input": texts, "truncate": True}).encode())
        try:
            with self.opener.open(request, timeout=12) as response:
                raw = response.read(2_000_001)
        except HTTPError as error:
            error.close()
            raise RuntimeError("Modèle local indisponible") from None
        except (URLError, OSError):
            raise RuntimeError("Moteur de recherche local inaccessible") from None
        if len(raw) > 2_000_000:
            raise RuntimeError("Réponse du modèle local trop volumineuse")
        try:
            data = json.loads(raw)
            vectors = data["embeddings"]
            if not isinstance(vectors, list) or len(vectors) != len(texts):
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise RuntimeError("Réponse du modèle local invalide") from None
        return vectors

    def __call__(self, text):
        return self.batch([text])[0]


def configured_embeddings(config):
    model = config.get("JARVIS_LOCAL_EMBEDDING_MODEL")
    if not model:
        return None
    if config.get("JARVIS_LOCAL_EMBEDDING_OFFLINE") != "1":
        raise ValueError("Confirmer que le moteur d’embeddings local fonctionne sans cloud")
    return LocalEmbeddings(model, int(config.get("JARVIS_LOCAL_EMBEDDING_PORT", "11434")))
