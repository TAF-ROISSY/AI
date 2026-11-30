"""Publie le bilan de la dernière nuit terminée dans le fil privé."""

import argparse
from datetime import datetime, time, timedelta
from pathlib import Path
import sqlite3
from time import time as timestamp
from zoneinfo import ZoneInfo

from .missions import Missions, external_alert_id

PARIS = ZoneInfo("Europe/Paris")
SOURCE = "nightly-report"


def night_window(end_date):
    start = datetime.combine(end_date - timedelta(days=1), time(23), PARIS)
    end = datetime.combine(end_date, time(7), PARIS)
    return int(start.timestamp()), int(end.timestamp())


def publish(missions, now):
    local = datetime.fromtimestamp(now, PARIS)
    end_date = local.date() if local.hour >= 7 else local.date() - timedelta(days=1)
    start, end = night_window(end_date)
    previous = external_alert_id(SOURCE, (end_date - timedelta(days=1)).isoformat())
    count = missions.night_count(start, end, exclude=previous)
    detail = f"Bilan de la nuit du {end_date:%d/%m/%Y} : {count} alerte(s) entre 23 h et 7 h (Paris)."
    _, created = missions.ingest_alert(SOURCE, end_date.isoformat(), detail, now)
    return created


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Base JARVIS introuvable")
    try:
        created = publish(Missions(args.database), int(timestamp()))
    except (OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print("Bilan publié." if created else "Bilan déjà publié.")


if __name__ == "__main__":
    main()
