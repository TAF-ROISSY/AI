"""Prépare une recette de retour arrière dans un nouveau répertoire privé."""

import argparse
import hashlib
import hmac
import re
import shutil
import tarfile
from pathlib import Path, PurePosixPath

from .backup import copy_database


def prepare(archive, expected, backup, destination):
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Empreinte SHA-256 invalide")
    with archive.open("rb") as package:
        digest = hashlib.sha256()
        for block in iter(lambda: package.read(65536), b""):
            digest.update(block)
        if not hmac.compare_digest(digest.hexdigest(), expected):
            raise ValueError("Empreinte de l’archive inattendue")
        package.seek(0)
        with tarfile.open(fileobj=package, mode="r:") as contents:
            members = contents.getmembers()
            names = set()
            regular = set()
            for member in members:
                name = PurePosixPath(member.name)
                if (member.name in names or not name.parts or name.parts[0] != "jarvis"
                        or ".." in name.parts or "\\" in member.name or ":" in member.name
                        or str(name) != member.name
                        or not (member.isdir() or member.isfile())):
                    raise ValueError("Archive incompatible avec la recette")
                names.add(member.name)
                if member.isfile():
                    regular.add(member.name)
            if not {"jarvis/index.html", "jarvis/server/preview.py"}.issubset(regular):
                raise ValueError("Paquet de recette incomplet")

            destination.mkdir(mode=0o700)
            try:
                for member in members:
                    target = destination.joinpath(*PurePosixPath(member.name).parts)
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with contents.extractfile(member) as source, target.open("xb") as output:
                        shutil.copyfileobj(source, output)
                copy_database(backup, destination / "memory.sqlite")
            except Exception:
                shutil.rmtree(destination)
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("backup", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        prepare(args.archive, args.sha256, args.backup, args.destination)
    except (ValueError, OSError, tarfile.TarError) as error:
        parser.error(str(error))
    print("Retour arrière préparé dans", args.destination)


if __name__ == "__main__":
    main()
