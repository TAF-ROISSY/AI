"""Exporte les notes d'un seul univers dans un nouveau fichier privé."""

import argparse
import json
import os
from pathlib import Path

from .memory import Memory


def export_file(database, realm, destination):
    if not database.is_file():
        raise ValueError("Base mémoire introuvable")
    notes = Memory(database).export_notes(realm)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write("[")
            count = 0
            for note in notes:
                stream.write(",\n" if count else "\n")
                json.dump(note, stream, ensure_ascii=False)
                count += 1
            stream.write("\n]\n")
    except Exception:
        destination.unlink()
        raise
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--realm", choices=("personal", "work"), required=True)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        print(f"{export_file(args.database, args.realm, args.destination)} note(s) exportée(s).")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
