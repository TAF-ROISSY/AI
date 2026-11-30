"""Adaptateur MCP 2025-11-25 local et en lecture seule."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .connectors import ConnectorPolicy, Connectors, Operation
from .missions import Missions


class Session:
    def __init__(self, missions, *, disabled=(), policy=None):
        def audit(actor, name, event):
            print(json.dumps({"actor": actor, "operation": name, "event": event}), file=sys.stderr, flush=True)
        self.registry = Connectors({"missions.list": Operation("missions:read", lambda _: missions.list())},
                                   audit, disabled={"missions.list"} if "missions_list" in disabled else (), policy=policy)
        self.permissions = {"missions:read"}
        self.state = "new"

    def dispatch(self, request):
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return self.error(None, -32600, "Requête invalide")
        identity, method = request.get("id"), request.get("method")
        if "id" not in request:
            if method == "notifications/initialized" and self.state == "initializing":
                self.state = "ready"
            return None
        params = request.get("params", {})
        if not isinstance(params, dict):
            return self.error(identity, -32602, "Paramètres invalides")
        if method == "initialize" and self.state == "new":
            self.state = "initializing"
            result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "jarvis-local", "version": "1.0"}}
        elif method == "ping":
            result = {}
        elif method not in {"tools/list", "tools/call"}:
            return self.error(identity, -32601, "Méthode inconnue")
        elif self.state != "ready":
            return self.error(identity, -32000, "Session non initialisée")
        elif method == "tools/list":
            result = {"tools": [{"name": "missions_list", "description": "Liste les missions locales",
                                 "inputSchema": {"type": "object", "additionalProperties": False}}]
                      if self.registry.available(self.permissions) else []}
        elif params.get("name") == "missions_list" and params.get("arguments", {}) == {}:
            try:
                rows = self.registry.invoke("missions.list", {}, actor="stdio", permissions=self.permissions)
            except (PermissionError, OSError):
                return self.error(identity, -32000, "Outil indisponible")
            result = {"content": [{"type": "text", "text": json.dumps(rows, ensure_ascii=False)}]}
        else:
            return self.error(identity, -32602, "Outil ou paramètres non reconnus")
        return {"jsonrpc": "2.0", "id": identity, "result": result}

    @staticmethod
    def error(identity, code, message):
        return {"jsonrpc": "2.0", "id": identity, "error": {"code": code, "message": message}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--disable-missions", action="store_true")
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Base locale introuvable")
    session = Session(Missions(args.database), disabled={"missions_list"} if args.disable_missions else (),
                      policy=ConnectorPolicy(args.database))
    while line := sys.stdin.buffer.readline(65537):
        if len(line) > 65536:
            break
        try:
            request = json.loads(line)
        except ValueError:
            response = session.error(None, -32700, "JSON invalide")
        else:
            try:
                response = session.dispatch(request)
            except sqlite3.Error:
                response = session.error(request.get("id"), -32000, "Registre local indisponible")
        if response is not None:
            print(json.dumps(response, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
