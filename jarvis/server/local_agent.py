"""Capacités locales limitées, utilisables sur Mac et Windows."""

import platform
from pathlib import Path

from .connectors import Operation


class LocalAgent:
    def __init__(self, folders):
        self._folders = {name: Path(path).resolve(strict=True) for name, path in folders.items()}

    @staticmethod
    def system_info(payload):
        return {"system": platform.system(), "architecture": platform.machine()}

    def list_folder(self, payload):
        folder = self._folders.get(payload.get("folder"))
        if folder is None:
            raise PermissionError("Dossier absent de la liste autorisée")
        if folder.resolve(strict=True) != folder or not folder.is_dir():
            raise PermissionError("Dossier autorisé indisponible")
        return sorted(
            entry.name for entry in folder.iterdir()
            if not entry.is_symlink()
        )

    def operations(self):
        return {
            "agent.system_info": Operation("agent:system:read", self.system_info),
            "agent.list_folder": Operation("agent:files:list", self.list_folder),
        }
