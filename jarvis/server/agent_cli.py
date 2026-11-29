"""Exécute localement une capacité de diagnostic déclarée."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from .connectors import Connectors
from .local_agent import LocalAgent
from .taf_ops import RejectRedirects


def report_url(port, server=None):
    if not 1 <= port <= 65535:
        raise ValueError("Port local invalide")
    if server is None:
        base = f"http://127.0.0.1:{port}"
    else:
        parsed = urlsplit(server)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.query or parsed.fragment):
            raise ValueError("Adresse HTTPS de l’hôte privé requise")
        base = server.rstrip("/")
    return base + "/api/v1/devices/report"


def run(argv, output=sys.stdout, journal=sys.stderr):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("system")
    files = commands.add_parser("list")
    files.add_argument("folder", type=Path)
    report = commands.add_parser("report")
    address = report.add_mutually_exclusive_group()
    address.add_argument("--port", type=int, default=8765)
    address.add_argument("--server")
    once = commands.add_parser("work-once")
    target = once.add_mutually_exclusive_group()
    target.add_argument("--port", type=int, default=8765)
    target.add_argument("--server")
    args = parser.parse_args(argv)

    if args.command in {"report", "work-once"}:
        token = os.environ.get("JARVIS_DEVICE_TOKEN")
        if not token or not token.isascii() or not token.isprintable():
            parser.error("Jeton de l’appareil valide requis")
        try:
            endpoint = report_url(args.port, args.server)
        except ValueError as error:
            parser.error(str(error))
        opener = build_opener(ProxyHandler({}), RejectRedirects())

        def submit(url, status):
            request = Request(url, data=json.dumps(status).encode(),
                              headers={"Content-Type": "application/json", "X-Jarvis-Device": token})
            with opener.open(request, timeout=5) as response:
                return json.loads(response.read(4096))

        try:
            if args.command == "report":
                result = submit(endpoint, LocalAgent.system_info({}))
            else:
                base = endpoint.removesuffix("report")
                job = submit(base + "claim-diagnostic", {}).get("job")
                if job is None:
                    result = {"processed": False}
                elif (not isinstance(job, dict) or job.get("operation") != "system_info"
                      or not isinstance(job.get("id"), str) or not re.fullmatch(r"[0-9a-f]{32}", job["id"])):
                    raise ValueError("Opération d’agent non autorisée")
                else:
                    submit(base + "complete-diagnostic", {"job_id": job["id"], "status": LocalAgent.system_info({})})
                    result = {"processed": True, "job_id": job["id"]}
        except (OSError, ValueError, AttributeError):
            parser.error("Diagnostic refusé ou serveur indisponible")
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
