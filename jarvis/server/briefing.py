"""Briefing à partir de sources vérifiées par leurs connecteurs."""

from datetime import datetime, timezone


def build_briefing(now, *, meetings=(), tasks=(), mail=(), limit=5):
    if now.utcoffset() is None or type(limit) is not int or not 1 <= limit <= 25:
        raise ValueError("Date avec fuseau et limite valides requises")

    def due(item):
        value = item["when"]
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("Date de briefing sans fuseau")
        return value.astimezone(timezone.utc)

    upcoming = [item for item in meetings if due(item) >= now]
    pending = [item for item in tasks if item["status"] == "open"]
    urgent = [item for item in mail if item["urgent"] is True and item["read"] is False]
    return {
        "as_of": now.isoformat(),
        "meetings": [{"title": item["title"], "when": due(item).isoformat()}
                     for item in sorted(upcoming, key=due)[:limit]],
        "tasks": [{"title": item["title"], "when": due(item).isoformat()}
                  for item in sorted(pending, key=due)[:limit]],
        "mail": [{"title": item["title"], "source": item["source"]} for item in urgent[:limit]],
    }
