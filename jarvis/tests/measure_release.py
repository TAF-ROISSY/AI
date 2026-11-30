"""Mesure une archive Git JARVIS avec des parcours HTTP locaux et sans service payant."""

import argparse
from contextlib import closing
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from jarvis.server.missions import Missions
from jarvis.server.rollback import prepare

FIXTURE_KEY = "local-release-measurement"


def measure(port):
    scenarios = {}
    outcomes = {}
    for name, path, headers, code in (
        ("service", "/health", {}, 200),
        ("budget_owner", "/api/v1/budget", {"X-Jarvis-Key": FIXTURE_KEY}, 200),
        ("budget_without_key", "/api/v1/budget", {}, 401),
    ):
        start = perf_counter_ns()
        with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as connection:
            connection.request("GET", path, headers=headers)
            response = connection.getresponse()
            raw = response.read(65537)
        elapsed = (perf_counter_ns() - start + 999_999) // 1_000_000
        scenarios[name] = {"latency_ms": elapsed, "cost_cents": 0}
        data = json.loads(raw) if len(raw) <= 65536 else None
        valid = response.status == code and isinstance(data, dict)
        if valid and name == "service":
            valid = isinstance(data.get("version"), str) and bool(data["version"])
        elif valid and name == "budget_owner":
            valid = data.get("monthly_remaining_cents") == 2000
        elif valid and name == "budget_without_key":
            valid = set(data) == {"detail"}
        outcomes[name] = valid
    return {"tests_passed": outcomes["service"] and outcomes["budget_owner"],
            "security_passed": outcomes["budget_without_key"], "scenarios": scenarios}


def measure_extracted(extracted, home):
    with subprocess.Popen(
        [sys.executable, "-E", "-B", "-m", "jarvis.server.preview", "--port", "0", "--database", "memory.sqlite"],
        cwd=extracted, env={"JARVIS_PREVIEW_KEY": FIXTURE_KEY, "HOME": str(home)},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
    ) as server:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(server.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=10):
                    raise ValueError("Le serveur de recette n’a pas annoncé son adresse")
                startup = os.read(server.stdout.fileno(), 512)
            match = re.fullmatch(rb"http://127\.0\.0\.1:([0-9]{1,5})/jarvis/\r?\n", startup)
            if not match or not 1 <= int(match[1]) <= 65535:
                raise ValueError("Adresse de recette invalide")
            return measure(int(match[1]))
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    server.kill()


def measure_archive(archive, digest):
    with TemporaryDirectory(prefix="jarvis-release-") as directory:
        root = Path(directory)
        fixture = root / "fixture.sqlite"
        Missions(fixture)
        extracted = root / "release"
        prepare(archive, digest, fixture, extracted)
        home = root / "home"
        home.mkdir()
        result = measure_extracted(extracted, home)
    return result


def collect(archive, reference):
    repo = Path(__file__).resolve().parents[2]
    digest = subprocess.check_output(
        ["sh", "jarvis/tests/package-preview.sh", str(archive)], cwd=repo, text=True, timeout=30
    ).strip()
    changes = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", reference + "...HEAD", "--", "jarvis/"],
        cwd=repo, timeout=30,
    )
    result = measure_archive(archive, digest)
    return {**result, "artifact_sha256": digest,
            "changed_files": changes.decode().strip("\0").split("\0") if changes else []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=lambda name: Path(name).resolve())
    parser.add_argument("--sha256", help="Empreinte d’une archive déjà produite")
    parser.add_argument("--reference", help="Empreinte Git complète de la référence de comparaison")
    args = parser.parse_args()
    if not args.archive or bool(args.reference) == bool(args.sha256):
        parser.error("Fournir une archive et exactement une référence Git ou une empreinte SHA-256")
    try:
        if args.sha256:
            report = {**measure_archive(args.archive, args.sha256), "artifact_sha256": args.sha256}
        else:
            if not re.fullmatch(r"[a-f0-9]{40}", args.reference):
                parser.error("Une empreinte Git complète est requise")
            report = collect(args.archive, args.reference)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["tests_passed"] and report["security_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
