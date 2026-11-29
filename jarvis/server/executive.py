"""Briefing et brouillon en lecture seule, sans transmission à un modèle."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .briefing import microsoft_briefing
from .followups import valid_conversation
from .icloud import ICloudMail
from .icloud_calendar import ICloudCalendar
from .microsoft import Microsoft

PARIS = ZoneInfo("Europe/Paris")


class Executive:
    def __init__(self, graph=None, task_list=None, icloud=None, calendar=None):
        self.graph, self.task_list, self.icloud, self.calendar = graph, task_list, icloud, calendar

    def outlook_threads(self, claims):
        if not self.graph:
            return "Compte Outlook requis pour lister les fils."
        page = self.graph.recent_threads(claims)
        seen, rows = set(), []
        for item in page["items"]:
            key = item.get("conversationId")
            if not valid_conversation(key) or key in seen:
                continue
            seen.add(key)
            rows.append(f"- {str(item.get('subject') or '(sans objet)')[:200]} · {key}")
            if len(rows) == 10:
                break
        return "\n".join(rows) or "Aucun fil Outlook disponible."

    def briefing(self, claims, now):
        lines = ["Briefing JARVIS · " + now.astimezone(PARIS).strftime("%d/%m/%Y %H:%M")]
        if self.graph:
            try:
                data = microsoft_briefing(self.graph, claims, now, now + timedelta(days=1), self.task_list)
            except (RuntimeError, ValueError):
                lines.append("Outlook, calendrier et To Do sont momentanément indisponibles.")
            else:
                lines.append("Rendez-vous et tâches :")
                for item in data["meetings"] + data["tasks"]:
                    moment = datetime.fromisoformat(item["when"]).astimezone(PARIS).strftime("%d/%m %H:%M")
                    lines.append(f"- {moment} · {item['title']}")
                if not data["meetings"] and not data["tasks"]:
                    lines.append("- Aucun élément à afficher.")
                lines.append("Messages Outlook urgents :")
                lines.extend([f"- {item['title']}" for item in data["mail"]] or ["- Aucun message urgent."])
                if data["partial"] or data["undated_or_invalid"]:
                    lines.append("Microsoft : résultats partiels ou éléments sans date exploitable.")
        if self.icloud:
            lines.append("Messages iCloud non lus :")
            try:
                messages = self.icloud.unread(claims, limit=5)
            except (RuntimeError, ValueError):
                lines.append("- Lecture indisponible.")
            else:
                lines.extend([f"- {item['subject'] or '(sans objet)'}" for item in messages["items"]]
                             or ["- Aucun message non lu."])
                if messages["truncated"]:
                    lines.append("- D’autres messages non lus sont disponibles.")
        if self.calendar:
            lines.append("Calendrier iCloud :")
            try:
                data = self.calendar.events(claims, now, now + timedelta(days=1), limit=5)
            except (RuntimeError, ValueError):
                lines.append("- Lecture indisponible.")
            else:
                for item in data["items"]:
                    stamp = datetime.fromisoformat(item["when"]).astimezone(PARIS)
                    label = stamp.strftime("%d/%m") + " · Toute la journée" if item["all_day"] else stamp.strftime("%d/%m %H:%M")
                    lines.append(f"- {label} · {item['title'] or '(sans titre)'}")
                if not data["items"]:
                    lines.append("- Aucun événement à afficher.")
                if data["truncated"] or data["omitted"]:
                    lines.append("Calendrier iCloud : résultats partiels.")
        return "\n".join(lines) if self.graph or self.icloud or self.calendar else "Aucun compte de briefing configuré."


def draft_reply(detail):
    if not isinstance(detail, str) or not 1 <= len(detail.strip()) <= 2000:
        raise ValueError("Texte du brouillon requis, 2000 caractères maximum")
    return f"Brouillon local à relire\n\nBonjour,\n\n{detail.strip()}\n\nBien cordialement,"


def configured_executive(owner, config):
    graph = task_list = icloud = calendar = None
    if config.get("JARVIS_GRAPH_ACCESS_TOKEN"):
        task_list = config.get("JARVIS_GRAPH_TASK_LIST")
        if not task_list:
            raise ValueError("Liste Microsoft To Do requise pour le briefing")
        graph = Microsoft(owner, lambda: config.get("JARVIS_GRAPH_ACCESS_TOKEN"))
    if any(config.get(key) for key in ("JARVIS_ICLOUD_USERNAME", "JARVIS_ICLOUD_APP_PASSWORD", "JARVIS_ICLOUD_CALDAV_URL")):
        if not config.get("JARVIS_ICLOUD_USERNAME") or not config.get("JARVIS_ICLOUD_APP_PASSWORD"):
            raise ValueError("Compte et mot de passe d’application iCloud requis")
        def credentials():
            return config["JARVIS_ICLOUD_USERNAME"], config["JARVIS_ICLOUD_APP_PASSWORD"]

        icloud = ICloudMail(owner, credentials)
        collection = config.get("JARVIS_ICLOUD_CALDAV_URL")
        if collection:
            try:
                calendar = ICloudCalendar(owner, credentials, collection)
            except ImportError:
                raise ValueError("Le calendrier iCloud nécessite requirements-calendar.txt") from None
    return Executive(graph=graph, task_list=task_list, icloud=icloud, calendar=calendar)
