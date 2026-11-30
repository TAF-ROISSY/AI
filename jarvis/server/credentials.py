"""Lecture de la clé propriétaire depuis un fichier de service privé."""

import os
from pathlib import Path
import stat


def owner_key(config):
    environment_key = config.get("JARVIS_PREVIEW_KEY")
    path = config.get("JARVIS_PREVIEW_KEY_FILE")
    directory = config.get("CREDENTIALS_DIRECTORY")
    if directory and not path:
        candidate = Path(directory) / "jarvis-owner-key"
        if candidate.exists():
            path = candidate
    if not path:
        if environment_key:
            return environment_key
        raise ValueError("Clé propriétaire JARVIS requise")
    if environment_key:
        raise ValueError("Configurer une seule source pour la clé propriétaire")
    try:
        # Ouvrir en non bloquant pour rejeter les fichiers spéciaux avant lecture.
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode) or (os.name == "posix" and metadata.st_mode & 0o077):
                raise ValueError("Le fichier de clé propriétaire doit être privé")
            raw = stream.read(1025)
            if len(raw) > 1024:
                raise ValueError("Fichier de clé propriétaire trop volumineux")
            key = raw.decode("ascii").rstrip("\r\n")
    except (OSError, UnicodeError):
        raise ValueError("Fichier de clé propriétaire illisible") from None
    if not 24 <= len(key) <= 1024 or any(char.isspace() or not char.isprintable() for char in key):
        raise ValueError("Clé propriétaire invalide")
    return key
