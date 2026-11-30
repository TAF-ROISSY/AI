"""Diagnostic local de l’hôte JARVIS, avec rapport JSON et code de sortie."""

import argparse
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import sqlite3
from time import time

from .missions import Missions

REQUIRED_TABLES = {"ai_usage", "mission"}
MIB = 1024 * 1024


def check_database(path):
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            if db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
                return {"ok": False, "reason": "integrity"}
            tables = {name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    except sqlite3.Error:
        return {"ok": False, "reason": "unavailable"}
    missing = sorted(REQUIRED_TABLES - tables)
    return {"ok": not missing, "missing_tables": missing}


def check_service(port):
    try:
        with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as connection:
            connection.request("GET", "/health")
            response = connection.getresponse()
            raw = response.read(4097)
        data = json.loads(raw) if response.status == 200 and len(raw) <= 4096 else None
        version = data.get("version") if isinstance(data, dict) else None
        return {"ok": isinstance(version, str) and bool(version.strip())}
    except (OSError, HTTPException, ValueError):
        return {"ok": False}


def inspect_host(database, *, minimum_free_mib, port=None, push=False, calendar=False):
    checks = {"sqlite": check_database(database)}
    try:
        free_mib = shutil.disk_usage(database.resolve().parent).free // MIB
        checks["disk"] = {"ok": free_mib >= minimum_free_mib, "free_mib": free_mib,
                          "minimum_free_mib": minimum_free_mib}
    except OSError:
        checks["disk"] = {"ok": False, "reason": "unavailable"}
    if port is not None:
        checks["service"] = check_service(port)
    if push:
        checks["web_push"] = {"ok": find_spec("pywebpush") is not None}
    if calendar:
        checks["calendar"] = {"ok": find_spec("icalendar") is not None}
    return {"ok": all(check["ok"] for check in checks.values()), "checks": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--minimum-free-mib", type=int, default=128)
    parser.add_argument("--port", type=int, help="Port du service JARVIS sur 127.0.0.1")
    parser.add_argument("--require-push", action="store_true")
    parser.add_argument("--require-calendar", action="store_true")
    parser.add_argument("--publish", action="store_true", help="Publier les transitions dans le fil privé")
    args = parser.parse_args()
    if args.minimum_free_mib < 1 or (args.port is not None and not 1 <= args.port <= 65535):
        parser.error("Seuil disque ou port invalide")
    report = inspect_host(args.database, minimum_free_mib=args.minimum_free_mib, port=args.port,
                          push=args.require_push, calendar=args.require_calendar)
    if args.publish:
        report["publication"] = {"ok": False}
        if report["checks"]["sqlite"]["ok"]:
            failures = [name for name, check in report["checks"].items() if not check["ok"]]
            try:
                changed = Missions(args.database).record_host_health(failures, int(time()))
                report["publication"] = {"ok": True, "alert_created": changed}
            except sqlite3.Error:
                report["ok"] = False
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
