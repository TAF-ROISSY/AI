"""Sélection locale des canaux selon la priorité, le contexte et l'heure."""

from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")


def channels(priority, mode, now, *, critical_allowed=False):
    """Le fil reste disponible même lorsque les interruptions sont suspendues."""
    if type(priority) is not int or not 0 <= priority <= 4:
        raise ValueError("Priorité invalide")
    if now.utcoffset() is None:
        raise ValueError("Date avec fuseau requise")
    hour = now.astimezone(PARIS).hour
    if priority == 4 or (priority == 0 and not critical_allowed):
        return ("inbox",)
    if hour >= 23 or hour < 7 or mode in {"night", "meeting", "dnd"}:
        return ("inbox", "push") if priority == 0 else ("inbox",)
    if mode == "drive":
        return ("inbox", "voice") if priority <= 1 else ("inbox",)
    return ("inbox", "push") if priority <= 1 else ("inbox",)
