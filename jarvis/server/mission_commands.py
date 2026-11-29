"""Commandes texte intégrées à la recette locale."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")


def handle(missions, command, argument, now):
    if command in {"/rappel", "/rappel-recurrent", "/rappel-urgent"}:
        minutes, _, detail = argument.strip().partition(" ")
        if not minutes.isascii() or not minutes.isdecimal() or len(minutes) > 5:
            return "Utilisez /rappel MINUTES TEXTE."
        delay = int(minutes)
        if not 0 <= delay <= 10080 or not 1 <= len(detail.strip()) <= 500:
            return "Indiquez un délai de 0 à 10080 minutes et un rappel de 1 à 500 caractères."
        recurring = command == "/rappel-recurrent"
        if recurring and delay == 0:
            return "Indiquez un intervalle d’au moins une minute."
        mission_id = missions.schedule(detail, now + delay * 60, priority=1 if command == "/rappel-urgent" else 2,
                                       repeat_seconds=delay * 60 if recurring else None)
        return f"Rappel planifié. Référence : {mission_id}"
    if command == "/annuler-rappel":
        return "Rappel annulé." if missions.cancel(argument.strip()) else "Rappel à venir introuvable."
    if command == "/alerte-lue":
        return "Alerte marquée comme lue." if missions.mark_read(argument.strip(), now) else "Alerte introuvable."
    if command == "/alertes-nuit":
        moment = datetime.fromtimestamp(now, PARIS)
        end_date = moment.date() + timedelta(days=1) if moment.hour >= 23 else moment.date()
        start = datetime.combine(end_date - timedelta(days=1), time(23), PARIS)
        end = datetime.combine(end_date, time(7), PARIS)
        missions.tick(now)
        rows = missions.night_report(int(start.timestamp()), min(now + 1, int(end.timestamp())))
        return "\n".join(row["detail"] for row in rows) or "Aucune alerte dans la plage de nuit."
    if command in {"/missions", "/alertes"}:
        missions.tick(now)
        rows = missions.list(inbox=command == "/alertes")
        states = {"scheduled": "planifié", "done": "terminé", "cancelled": "annulé"}
        lines = []
        for row in rows:
            date = datetime.fromtimestamp(row["due"], PARIS).strftime("%d/%m %H:%M")
            lines.append(f"{date} · {states[row['state']]} · {row['detail']} · {row['id']}")
        return "\n".join(lines) or "Aucun rappel."
    return None
