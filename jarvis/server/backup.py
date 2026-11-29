"""Crée une copie SQLite cohérente et vérifiée dans un nouveau fichier privé."""

import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def copy_database(source, destination):
    if not source.is_file():
        raise ValueError("Base source introuvable")
    fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as live:
            with closing(sqlite3.connect(destination)) as copy:
                live.backup(copy)
                if copy.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("Contrôle d’intégrité de la copie en échec")
    except Exception:
        destination.unlink()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        copy_database(args.source, args.destination)
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print("Copie vérifiée.")


if __name__ == "__main__":
    main()
