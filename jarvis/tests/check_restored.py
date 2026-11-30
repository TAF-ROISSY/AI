"""Exerce l'archive Git et une sauvegarde SQLite dans une recette jetable."""

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
from urllib.request import Request, urlopen

from jarvis.server.backup import copy_database
from jarvis.server.preview import make_server
from jarvis.server.rollback import prepare

FIRST = "notefixtureavant"
LATER = "notefixtureapres"
RESTORED = "notefixturerestauree"


@contextmanager
def local_server(database):
    key = "rollback-drill-fixture"
    with make_server(0, key, database) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()

        def chat(message):
            request = Request(f"http://127.0.0.1:{server.server_port}/api/v1/chat",
                              data=json.dumps({"message": message}).encode(),
                              headers={"Content-Type": "application/json", "X-Jarvis-Key": key})
            with urlopen(request, timeout=3) as response:
                return json.load(response)["reply"]

        try:
            yield chat
        finally:
            server.shutdown()
            thread.join()


def expect(actual, expected):
    if actual != expected:
        raise RuntimeError(f"Réponse de recette inattendue : {actual!r}, attendu {expected!r}")


def verify_restored():
    with local_server(Path("memory.sqlite")) as chat:
        expect(chat("/chercher " + FIRST), FIRST)
        if LATER in chat("/chercher " + LATER):
            raise RuntimeError("La restauration contient une modification postérieure à la sauvegarde")
        expect(chat("/noter " + RESTORED), "Note enregistrée.")
        expect(chat("/chercher " + RESTORED), RESTORED)


def drill():
    repo = Path(__file__).resolve().parents[2]
    with TemporaryDirectory(prefix="jarvis-rollback-") as directory:
        root = Path(directory)
        archive, live, backup, restored = (
            root / name for name in ("jarvis.tar", "live.sqlite", "backup.sqlite", "restored")
        )
        digest = subprocess.check_output(
            ["sh", "jarvis/tests/package-preview.sh", str(archive)], cwd=repo, text=True, timeout=30
        ).strip()
        with local_server(live) as chat:
            expect(chat("/noter " + FIRST), "Note enregistrée.")
            copy_database(live, backup)
            backup_before = backup.read_bytes()
            expect(chat("/noter " + LATER), "Note enregistrée.")
            prepare(archive, digest, backup, restored)
            subprocess.run(
                [sys.executable, "-E", "-B", "-m", "jarvis.tests.check_restored", "--verify-restored"],
                cwd=restored, check=True, timeout=30,
            )
            expect(chat("/chercher " + LATER), LATER)
            if RESTORED in chat("/chercher " + RESTORED) or backup.read_bytes() != backup_before:
                raise RuntimeError("La recette restaurée a modifié la source ou la sauvegarde")
        print("Retour arrière vérifié sur l’archive Git, la sauvegarde et le serveur HTTP restauré.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-restored", action="store_true", help=argparse.SUPPRESS)
    if parser.parse_args().verify_restored:
        verify_restored()
    else:
        drill()
