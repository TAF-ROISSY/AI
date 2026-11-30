"""Chiffrer ou restaurer une sauvegarde SQLite privée avec AES-256-GCM."""

import argparse
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .backup import copy_database

MAGIC = b"JARVIS-SQLITE-1\n"
NONCE_LENGTH = 12
TAG_LENGTH = 16
BLOCK = 1024 * 1024


def encrypt(source, target, key, cipher, algorithms, modes):
    nonce = os.urandom(NONCE_LENGTH)
    transform = cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
    transform.authenticate_additional_data(MAGIC)
    with source.open("rb") as reader, target.open("xb") as writer:
        writer.write(MAGIC + nonce)
        for block in iter(lambda: reader.read(BLOCK), b""):
            writer.write(transform.update(block))
        writer.write(transform.finalize())
        writer.write(transform.tag)


def decrypt(source, target, key, cipher, algorithms, modes):
    with source.open("rb") as reader:
        if reader.read(len(MAGIC)) != MAGIC:
            raise ValueError("Format de sauvegarde inconnu")
        nonce = reader.read(NONCE_LENGTH)
        end = reader.seek(0, os.SEEK_END)
        start = len(MAGIC) + NONCE_LENGTH
        remaining = end - start - TAG_LENGTH
        if remaining <= 0:
            raise ValueError("Sauvegarde tronquée")
        reader.seek(end - TAG_LENGTH)
        tag = reader.read(TAG_LENGTH)
        reader.seek(start)
        transform = cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
        transform.authenticate_additional_data(MAGIC)
        with target.open("xb") as writer:
            while remaining:
                block = reader.read(min(remaining, BLOCK))
                if not block:
                    raise ValueError("Sauvegarde tronquée")
                writer.write(transform.update(block))
                remaining -= len(block)
            writer.write(transform.finalize())


def transfer(operation, source, destination, key):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    if len(key) != 32:
        raise ValueError("La clé doit contenir exactement 32 octets aléatoires")
    if operation not in {"create", "restore"}:
        raise ValueError("Opération inconnue")
    with TemporaryDirectory(prefix=".jarvis-backup-", dir=destination.parent) as directory:
        snapshot = Path(directory) / "snapshot.sqlite"
        result = Path(directory) / "result"
        if operation == "create":
            copy_database(source, snapshot)
            encrypt(snapshot, result, key, Cipher, algorithms, modes)
            result.chmod(0o600)
        else:
            try:
                decrypt(source, snapshot, key, Cipher, algorithms, modes)
            except InvalidTag:
                raise ValueError("Clé incorrecte ou sauvegarde altérée") from None
            copy_database(snapshot, result)
        os.link(result, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "restore"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--key-file", required=True, type=Path)
    args = parser.parse_args()
    try:
        with args.key_file.open("rb") as stream:
            key = stream.read(33)
        transfer(args.operation, args.source, args.destination, key)
    except ImportError:
        parser.error("Installer les dépendances facultatives de sauvegarde")
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
