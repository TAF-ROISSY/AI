"""Compare un relevé mensuel normalisé au registre IA, en lecture seule."""

import argparse
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import re
import sqlite3

from .provider_config import KEYS


def reconcile(database, statement):
    if not isinstance(statement, dict) or set(statement) != {"month", "currency", "providers"}:
        raise ValueError("Champs attendus : month, currency, providers")
    month = statement["month"]
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError("Mois attendu au format AAAA-MM")
    date.fromisoformat(month + "-01")
    reported = statement["providers"]
    if statement["currency"] != "EUR" or not isinstance(reported, dict) or not reported or any(
        name not in KEYS or type(amount) is not int or not 0 <= amount <= 1_000_000_000
        for name, amount in reported.items()
    ):
        raise ValueError("Relevé attendu en centimes EUR par fournisseur pris en charge")

    uri = Path(database).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(ai_usage)")}
        provider_column = "provider" if "provider" in columns else "NULL AS provider"
        local = {
            provider: (charged, pending)
            for provider, charged, pending in db.execute(f"""
                SELECT {provider_column}, SUM(COALESCE(charged, 0)),
                       SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END)
                FROM ai_usage WHERE month=? GROUP BY provider
            """, (month,))
        }

    rows = []
    for provider in sorted((set(local) | reported.keys()) - {None}):
        charged, pending = local.get(provider, (0, 0))
        billed = reported.get(provider)
        rows.append({
            "provider": provider, "reported_cents": billed,
            "charged_cents": charged, "pending_cents": pending,
            "difference_cents": None if billed is None else billed - charged,
        })

    unassigned_charged, unassigned_pending = local.get(None, (0, 0))
    return {
        "month": month, "currency": "EUR", "providers": rows,
        "unassigned_charged_cents": unassigned_charged, "unassigned_pending_cents": unassigned_pending,
        "totals_match": not (unassigned_charged or unassigned_pending) and all(
            row["difference_cents"] == 0 and row["pending_cents"] == 0 for row in rows
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--statement", type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.statement.open("rb") as source:
            raw = source.read(16_385)
        if len(raw) > 16_384:
            raise ValueError("Relevé trop volumineux")
        result = reconcile(args.database, json.loads(raw))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(2, f"Rapprochement impossible. {error}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["totals_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
