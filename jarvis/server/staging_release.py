"""Prépare et sélectionne des versions validées dans un répertoire de recette privé."""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tarfile
from tempfile import TemporaryDirectory

from .review_release import inspect
from .rollback import prepare


def release_name(digest):
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Empreinte SHA-256 invalide")
    return "release-" + digest


@contextmanager
def locked(root):
    root.mkdir(mode=0o700, exist_ok=True)
    metadata = root.lstat()
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise ValueError("Le répertoire de recette doit être privé et appartenir au compte courant")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def stage(root, archive, approved, backup, baseline, candidate, allowed_files):
    name = release_name(approved)
    review = inspect(baseline, candidate, archive, allowed_files)
    if not review["ready_for_review"] or review["sha256"] != approved:
        raise ValueError("L’archive approuvée ne correspond pas à une revue admissible")
    with locked(root), TemporaryDirectory(prefix=".prepare-", dir=root) as scratch:
        destination = root / name
        if destination.exists() or destination.is_symlink():
            raise FileExistsError("Version de recette déjà préparée")
        release = Path(scratch) / name
        prepare(archive, approved, backup, release)
        release.rename(destination)
    return name


def select(root, approved, expected_current):
    name = release_name(approved)
    expected = None if expected_current is None else release_name(expected_current)
    with locked(root):
        active = root / "current"
        current = os.readlink(active) if active.is_symlink() else None
        if (active.exists() and current is None) or current != expected:
            raise ValueError("La version active a changé ou ne correspond pas")
        release = root / name
        if release.is_symlink() or not (release / "jarvis/server/preview.py").is_file() or not (
            release / "memory.sqlite"
        ).is_file():
            raise ValueError("Version de recette non préparée")
        with TemporaryDirectory(prefix=".switch-", dir=root) as scratch:
            pointer = Path(scratch) / "current"
            pointer.symlink_to(name, target_is_directory=True)
            pointer.replace(active)
        return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Répertoire privé de recette")
    subparsers = parser.add_subparsers(dest="operation", required=True)
    staging = subparsers.add_parser("prepare")
    staging.add_argument("--archive", type=Path, required=True)
    staging.add_argument("--backup", type=Path, required=True)
    staging.add_argument("--baseline", type=Path, required=True)
    staging.add_argument("--candidate", type=Path, required=True)
    staging.add_argument("--allow-file", action="append", required=True)
    staging.add_argument("--approved-sha256", required=True)
    switching = subparsers.add_parser("select")
    switching.add_argument("--approved-sha256", required=True)
    switching.add_argument("--expected-current", required=True, help="Empreinte active ou 'none'")
    args = parser.parse_args()
    try:
        if args.operation == "prepare":
            name = stage(args.root, args.archive, args.approved_sha256, args.backup,
                         args.baseline, args.candidate, set(args.allow_file))
            print(json.dumps({"prepared": name}))
        else:
            expected = None if args.expected_current == "none" else args.expected_current
            previous = select(args.root, args.approved_sha256, expected)
            print(json.dumps({"selected": release_name(args.approved_sha256), "previous": previous}))
    except (ValueError, OSError, sqlite3.Error, tarfile.TarError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
