"""Exécute localement une capacité de diagnostic déclarée."""

import argparse
import json
import sys
from pathlib import Path

from .connectors import Connectors
from .local_agent import LocalAgent


def run(argv, output=sys.stdout, journal=sys.stderr):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("system")
    files = commands.add_parser("list")
    files.add_argument("folder", type=Path)
    args = parser.parse_args(argv)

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
