"""Exécute localement une capacité de diagnostic déclarée."""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, build_opener

from .connectors import Connectors
from .local_agent import LocalAgent
from .taf_ops import RejectRedirects


def run(argv, output=sys.stdout, journal=sys.stderr):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("system")
    files = commands.add_parser("list")
    files.add_argument("folder", type=Path)
    report = commands.add_parser("report")
    report.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)

    if args.command == "report":
        token = os.environ.get("JARVIS_DEVICE_TOKEN")
        if not token or not token.isascii() or not token.isprintable() or not 1 <= args.port <= 65535:
            parser.error("Jeton de l'appareil et port local valides requis")
        status = LocalAgent.system_info({})
        request = Request(f"http://127.0.0.1:{args.port}/api/v1/devices/report",
                          data=json.dumps(status).encode(),
                          headers={"Content-Type": "application/json", "X-Jarvis-Device": token})
        try:
            with build_opener(RejectRedirects()).open(request, timeout=5) as response:
                result = json.loads(response.read(4096))
        except (OSError, ValueError):
            parser.error("Diagnostic refusé ou serveur local indisponible")
        json.dump(result, output)
        output.write("\n")
        return

    def audit(actor, name, event):
        json.dump({"actor": actor, "operation": name, "event": event}, journal)
        journal.write("\n")
        journal.flush()

    folders = {"local": args.folder} if args.command == "list" else {}
    try:
        registry = Connectors(LocalAgent(folders).operations(), audit)
        operation = "agent.system_info" if args.command == "system" else "agent.list_folder"
        permission = "agent:system:read" if args.command == "system" else "agent:files:list"
        payload = {} if args.command == "system" else {"folder": "local"}
        result = registry.invoke(operation, payload, actor="local", permissions={permission})
    except OSError as error:
        parser.error(str(error))
    json.dump(result, output, ensure_ascii=False)
    output.write("\n")


if __name__ == "__main__":
    run(sys.argv[1:])
