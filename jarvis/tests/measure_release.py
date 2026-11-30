"""Mesure une archive Git JARVIS avec des parcours HTTP locaux et sans service payant."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
from time import perf_counter_ns
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from jarvis.server.preview import make_server
from jarvis.server.rollback import prepare
from jarvis.server.missions import Missions


def measure(database):
    key = "local-release-measurement"
    with make_server(0, key, database) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            scenarios = {}
            outcomes = {}
            for name, path, headers, code in (
                ("service", "/health", {}, 200),
                ("budget_owner", "/api/v1/budget", {"X-Jarvis-Key": key}, 200),
                ("budget_without_key", "/api/v1/budget", {}, 401),
            ):
                start = perf_counter_ns()
                try:
                    with urlopen(Request(base + path, headers=headers), timeout=3) as response:
                        status, data = response.status, json.load(response)
                except HTTPError as error:
                    with error:
                        status, data = error.code, json.load(error)
                elapsed = (perf_counter_ns() - start + 999_999) // 1_000_000
                scenarios[name] = {"latency_ms": elapsed, "cost_cents": 0}
                valid = status == code and isinstance(data, dict)
                if valid and name == "service":
                    valid = isinstance(data.get("version"), str) and bool(data["version"])
                elif valid and name == "budget_owner":
                    valid = data.get("monthly_remaining_cents") == 2000
                elif valid and name == "budget_without_key":
                    valid = set(data) == {"detail"}
                outcomes[name] = valid
            return {"tests_passed": outcomes["service"] and outcomes["budget_owner"],
                    "security_passed": outcomes["budget_without_key"], "scenarios": scenarios}
        finally:
            server.shutdown()
            thread.join()


def collect(archive, reference):
    repo = Path(__file__).resolve().parents[2]
    digest = subprocess.check_output(
        ["sh", "jarvis/tests/package-preview.sh", str(archive)], cwd=repo, text=True, timeout=30
    ).strip()
    changes = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", reference + "...HEAD", "--", "jarvis/"],
        cwd=repo, timeout=30,
    )
    with TemporaryDirectory(prefix="jarvis-release-") as directory:
        root = Path(directory)
        fixture = root / "fixture.sqlite"
        Missions(fixture)
        extracted = root / "release"
        prepare(archive, digest, fixture, extracted)
        raw = subprocess.check_output(
            [sys.executable, "-E", "-B", "-m", "jarvis.tests.measure_release", "--measure"],
            cwd=extracted, timeout=30,
        )
    result = json.loads(raw)
    return {**result, "artifact_sha256": digest,
            "changed_files": changes.decode().strip("\0").split("\0") if changes else []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=lambda name: Path(name).resolve())
    parser.add_argument("--reference", help="Empreinte Git complète de la référence de comparaison")
    parser.add_argument("--measure", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.measure:
        report = measure(Path("memory.sqlite"))
    else:
        if not args.archive or not args.reference or len(args.reference) != 40 or any(
            char not in "0123456789abcdef" for char in args.reference
        ):
            parser.error("Une archive de sortie et une empreinte Git complète sont requises")
        report = collect(args.archive, args.reference)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["tests_passed"] and report["security_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
