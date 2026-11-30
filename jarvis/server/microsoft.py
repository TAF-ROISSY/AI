"""Lectures Microsoft Graph pour le briefing du propriétaire."""

import json
from datetime import timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener

from .followups import valid_conversation
from .taf_ops import RejectRedirects


class Microsoft:
    def __init__(self, owner, token, *, opener=None):
        self._owner = owner
        self._token = token
        self._opener = opener if opener is not None else build_opener(RejectRedirects())

    def inbox(self, claims):
        return self._list(claims, "/me/mailFolders/inbox/messages", {
            "$select": "id,subject,importance,isRead,receivedDateTime",
            "$filter": "isRead eq false and importance eq 'high'",
        })

    def recent_threads(self, claims):
        return self._list(claims, "/me/mailFolders/inbox/messages", {
            "$select": "subject,conversationId,receivedDateTime",
            "$orderby": "receivedDateTime desc",
        })

    def incoming_thread(self, claims, conversation, after):
        if not valid_conversation(conversation) or after.utcoffset() is None:
            raise ValueError("Fil Outlook ou date invalide")
        since = after.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return self._list(claims, "/me/mailFolders/inbox/messages", {
            "$select": "id,receivedDateTime",
            "$filter": f"conversationId eq '{conversation}' and receivedDateTime gt {since}",
        })

    def calendar(self, claims, start, end):
        if (start.utcoffset() is None or end.utcoffset() is None
                or not timedelta(0) < end - start <= timedelta(days=31)):
            raise ValueError("Période d’agenda invalide")
        return self._list(claims, "/me/calendarView", {
            "startDateTime": start.isoformat(), "endDateTime": end.isoformat(),
            "$select": "id,subject,start,end,isCancelled",
        })

    def task_lists(self, claims):
        return self._list(claims, "/me/todo/lists", {"$select": "id,displayName"})

    @staticmethod
    def _tasks_path(list_id):
        if (not isinstance(list_id, str) or not 1 <= len(list_id) <= 236
                or list_id in {".", ".."} or any(ch in list_id for ch in "/\\%")):
            raise ValueError("Liste de tâches invalide")
        return "/me/todo/lists/" + quote(list_id, safe="") + "/tasks"

    def tasks(self, claims, list_id):
        self._owner.require(claims)
        return self._list(claims, self._tasks_path(list_id), {"$select": "id,title,status,dueDateTime"})

    def create_task(self, claims, list_id, title):
        self._owner.require(claims)
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 255:
            raise ValueError("Titre de tâche invalide")
        result = self._request(claims, self._tasks_path(list_id), {"title": title.strip()})
        if not isinstance(result, dict) or not isinstance(result.get("id"), str) or not result["id"]:
            raise RuntimeError("Réponse de création Microsoft inattendue")
        return result["id"]

    def _list(self, claims, path, query):
        result = self._request(claims, path + "?" + urlencode({**query, "$top": 25}))
        if not isinstance(result, dict) or not isinstance(result.get("value"), list):
            raise RuntimeError("Réponse Microsoft inattendue")
        return {"items": result["value"][:25], "truncated": bool(result.get("@odata.nextLink")) or len(result["value"]) > 25}

    def _request(self, claims, path, payload=None):
        self._owner.require(claims)
        token = self._token()
        if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or " " in token:
            raise ValueError("Jeton Microsoft indisponible")
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        request = Request("https://graph.microsoft.com/v1.0" + path, data=data, headers=headers)
        try:
            with self._opener.open(request, timeout=15) as result:
                raw = result.read(1_000_001)
        except HTTPError as error:
            error.close()
            raise RuntimeError(f"Requête Microsoft refusée ({error.code})") from None
        except (URLError, TimeoutError, OSError):
            raise RuntimeError("Microsoft Graph injoignable") from None
        if len(raw) > 1_000_000:
            raise RuntimeError("Réponse Microsoft trop volumineuse")
        try:
            return json.loads(raw)
        except ValueError:
            raise RuntimeError("Réponse Microsoft invalide") from None
