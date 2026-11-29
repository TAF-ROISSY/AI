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


def microsoft_datetime(field):
    if not isinstance(field, dict):
        raise ValueError("Date Microsoft invalide")
    try:
        stamp = datetime.fromisoformat(field["dateTime"].replace("Z", "+00:00"))
        if stamp.utcoffset() is None:
            if field.get("timeZone") not in {"UTC", "Etc/UTC"}:
                raise ValueError()
            stamp = stamp.replace(tzinfo=timezone.utc)
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ValueError("Date Microsoft invalide") from None
    return stamp


def microsoft_briefing(client, claims, now, end, task_list, *, limit=5):
    """Convertit les lectures Graph en résumé borné. Signale les valeurs omises."""
    mail, calendar = client.inbox(claims), client.calendar(claims, now, end)
    tasks = client.tasks(claims, task_list)
    omitted = 0

    def items(page, title, date):
        nonlocal omitted
        for item in page["items"]:
            if not isinstance(item.get(title), str):
                omitted += 1
                continue
            try:
                stamp = microsoft_datetime(item.get(date))
            except ValueError:
                omitted += 1
                continue
            yield {"title": item[title], "when": stamp, "status": "open"}

    meetings = {**calendar, "items": [item for item in calendar["items"] if not item.get("isCancelled")]}
    open_tasks = {**tasks, "items": [item for item in tasks["items"]
                                   if item.get("status") in {"notStarted", "inProgress", "waitingOnOthers", "deferred"}]}
    unread = [{"title": item["subject"], "source": item["id"], "urgent": True, "read": False}
              for item in mail["items"] if item.get("importance") == "high" and item.get("isRead") is False
              and isinstance(item.get("subject"), str) and isinstance(item.get("id"), str)]
    result = build_briefing(now, meetings=list(items(meetings, "subject", "start")),
                            tasks=list(items(open_tasks, "title", "dueDateTime")), mail=unread, limit=limit)
    return {**result, "partial": any(page.get("truncated") for page in (mail, calendar, tasks)),
            "undated_or_invalid": omitted}
