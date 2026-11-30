"""Marque comme incertaine une action dont le processus d'exécution a été arrêté."""

import argparse
from contextlib import closing
from pathlib import Path
import re
import sqlite3


def recover(database, action_id):
    if not isinstance(action_id, str) or not re.fullmatch(r"[a-f0-9]{32}", action_id):
        raise ValueError("Identifiant d’action invalide")
    uri = Path(database).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        cursor = db.execute(
            "UPDATE approval SET state='uncertain' WHERE id=? AND state='running'", (action_id,)
        )
        return cursor.rowcount == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--executor-stopped", action="store_true", required=True,
                        help="Confirme que le processus qui exécutait l’action est arrêté")
    args = parser.parse_args()
    try:
        changed = recover(args.database, args.action)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
    if not changed:
        parser.exit(1, "Aucune action en cours ne correspond à cette référence.\n")
    print("Action marquée comme incertaine. Vérifier le résultat avant rapprochement.")


if __name__ == "__main__":
    main()
