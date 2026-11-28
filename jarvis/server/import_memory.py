"""Import manuel de notes dans la mémoire privée JARVIS."""

import argparse
import json
from pathlib import Path

from .memory import Memory

MAX_BYTES = 2_000_000


def import_file(database, realm, file, source=None):
    with file.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Fichier limité à 2 Mo")
    content = data.decode("utf-8-sig")
    if file.suffix.lower() == ".json":
        notes = json.loads(content)
        if not isinstance(notes, list):
            raise ValueError("Une liste JSON de notes est attendue")
    elif file.suffix.lower() in {".md", ".txt"}:
        if not source:
            raise ValueError("Indiquez la provenance du fichier avec --source")
        notes = [{"text": content, "source": source}]
    else:
        raise ValueError("Format pris en charge : JSON, Markdown ou texte")
    return Memory(database).import_notes(realm, notes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--realm", choices=("personal", "work"), required=True)
    parser.add_argument("--source")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        count = import_file(args.database, args.realm, args.file, args.source)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"{count} note(s) importée(s).")


if __name__ == "__main__":
    main()
