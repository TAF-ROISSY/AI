"""Lecture d'une collection CalDAV iCloud configurée côté serveur."""

import base64
import re
from datetime import date, datetime, time, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

from .taf_ops import RejectRedirects

PARIS = ZoneInfo("Europe/Paris")
DAV = "{DAV:}"
CALDAV = "{urn:ietf:params:xml:ns:caldav}"


class ICloudCalendar:
    def __init__(self, owner, credentials, collection, *, opener=None, parse=None):
        url = urlsplit(collection)
        if (url.scheme != "https" or not re.fullmatch(r"(?:p[0-9]+-)?caldav\.icloud\.com", url.netloc)
                or not url.path.startswith("/") or url.path == "/" or url.query or url.fragment):
            raise ValueError("URL de collection CalDAV iCloud invalide")
        self._owner, self._credentials, self._collection = owner, credentials, collection
        self._opener = opener if opener is not None else build_opener(ProxyHandler({}), RejectRedirects())
        if parse is None:
            from icalendar import Calendar
            parse = Calendar.from_ical
        self._parse = parse

    def events(self, claims, start, end, *, limit=10):
        self._owner.require(claims)
        if (start.utcoffset() is None or end.utcoffset() is None
                or not timedelta(0) < end - start <= timedelta(days=31)
                or type(limit) is not int or not 1 <= limit <= 25):
            raise ValueError("Période et limite de calendrier invalides")
        lower, upper = (stamp.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ") for stamp in (start, end))
        body = f"""<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
<d:prop><c:calendar-data><c:expand start="{lower}" end="{upper}"/></c:calendar-data></d:prop>
<c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">
<c:time-range start="{lower}" end="{upper}"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>"""
        username, password = self._credentials()
        if not username or not password or ":" in username:
            raise RuntimeError("Compte iCloud à configurer")
        encoded = base64.b64encode(f"{username}:{password}".encode()).decode()
        request = Request(self._collection, method="REPORT", data=body.encode(), headers={
            "Authorization": "Basic " + encoded, "Depth": "1", "Content-Type": "application/xml; charset=UTF-8",
        })
        try:
            with self._opener.open(request, timeout=15) as response:
                if response.status != 207:
                    raise RuntimeError("Réponse calendrier iCloud inattendue")
                raw = response.read(1_000_001)
        except HTTPError as error:
            error.close()
            raise RuntimeError("Lecture calendrier iCloud refusée") from None
        except (URLError, OSError):
            raise RuntimeError("Calendrier iCloud indisponible") from None
        if len(raw) > 1_000_000:
            raise RuntimeError("Réponse calendrier iCloud trop volumineuse")
        try:
            text = raw.decode("utf-8")
            if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
                raise ValueError()
            root = ElementTree.fromstring(text)
            if root.tag != DAV + "multistatus":
                raise ValueError()
        except (UnicodeError, ValueError, ElementTree.ParseError):
            raise RuntimeError("Réponse XML du calendrier invalide") from None

        items, omitted = [], 0
        for item in root.findall(DAV + "response"):
            for prop in item.findall(DAV + "propstat"):
                status = (prop.findtext(DAV + "status") or "").split()
                data = prop.findtext(f"{DAV}prop/{CALDAV}calendar-data")
                if len(status) < 2 or status[1] != "200" or not data:
                    omitted += 1
                    continue
                try:
                    calendar = self._parse(data)
                except (TypeError, ValueError):
                    omitted += 1
                    continue
                for event in calendar.walk("VEVENT"):
                    if str(event.get("STATUS", "")).upper() == "CANCELLED":
                        continue
                    if any(event.get(name) is not None for name in ("RRULE", "RDATE", "EXDATE")):
                        omitted += 1
                        continue
                    begin, finish = self._when(event.get("DTSTART")), self._when(event.get("DTEND"))
                    if begin is None:
                        omitted += 1
                        continue
                    duration = getattr(event.get("DURATION"), "dt", None)
                    if finish is None and isinstance(duration, timedelta) and duration > timedelta(0):
                        finish = (begin[0] + duration, begin[1])
                    if finish is None and begin[1]:
                        finish = (begin[0] + timedelta(days=1), True)
                    if begin[0] >= end or (finish[0] <= start if finish else begin[0] < start):
                        continue
                    items.append((begin[0], str(event.get("SUMMARY", ""))[:300], begin[1], str(event.get("UID", ""))[:500]))
        items.sort()
        return {"items": [{"when": stamp.isoformat(), "title": title, "all_day": all_day, "id": identity}
                          for stamp, title, all_day, identity in items[:limit]],
                "truncated": len(items) > limit, "omitted": omitted}

    @staticmethod
    def _when(property_value):
        value = getattr(property_value, "dt", None)
        if isinstance(value, datetime):
            return (value if value.utcoffset() is not None else value.replace(tzinfo=PARIS)), False
        if isinstance(value, date):
            return datetime.combine(value, time.min, PARIS), True
        return None
