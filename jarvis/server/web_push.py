"""Abonnements privés et remise d'alertes urgentes à un transport Web Push configuré."""

import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")


class PushInbox:
    def __init__(self, path, owner, hosts, sender):
        self.path, self.owner, self.hosts, self.sender = path, owner, frozenset(hosts), sender
        if not self.hosts or not callable(sender):
            raise ValueError("Transport et destinations Web Push requis")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS push_subscription (endpoint TEXT PRIMARY KEY, data TEXT NOT NULL)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS push_attempt (
                    alert TEXT NOT NULL, endpoint TEXT NOT NULL, state TEXT NOT NULL,
                    PRIMARY KEY(alert,endpoint)
                )
            """)

    def subscribe(self, claims, data):
        self.owner.require(claims)
        if not isinstance(data, dict) or not isinstance(data.get("endpoint"), str):
            raise ValueError("Abonnement invalide")
        endpoint = data["endpoint"]
        parsed = urlsplit(endpoint)
        keys = data.get("keys")
        if (len(endpoint) > 2048 or parsed.scheme != "https" or parsed.netloc not in self.hosts
                or parsed.fragment or not parsed.path or not isinstance(keys, dict)
                or any(not isinstance(keys.get(key), str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", keys[key])
                       for key in ("auth", "p256dh"))):
            raise ValueError("Abonnement invalide")
        data = {"endpoint": endpoint, "keys": {key: keys[key] for key in ("auth", "p256dh")}}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT 1 FROM push_subscription WHERE endpoint=?", (endpoint,)).fetchone()
            if not existing and db.execute("SELECT COUNT(*) FROM push_subscription").fetchone()[0] >= 10:
                raise ValueError("Limite d’abonnements atteinte")
            db.execute("""
                INSERT INTO push_subscription VALUES (?,?)
                ON CONFLICT(endpoint) DO UPDATE SET data=excluded.data
            """, (endpoint, json.dumps(data)))

    def unsubscribe(self, claims, endpoint):
        self.owner.require(claims)
        if not isinstance(endpoint, str):
            raise ValueError("Abonnement invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM push_subscription WHERE endpoint=?", (endpoint,))

    def deliver(self, alerts, now):
        hour = datetime.fromtimestamp(now, PARIS).hour
        if hour < 7 or hour >= 23:
            return 0
        count = 0
        with closing(sqlite3.connect(self.path)) as db:
            subscriptions = db.execute("SELECT endpoint,data FROM push_subscription").fetchall()
            for alert in alerts:
                if alert["priority"] != 1 or not 0 <= now - alert["finished"] < 1800:
                    continue
                for endpoint, data in subscriptions:
                    with db:
                        claimed = db.execute("""
                            INSERT INTO push_attempt(alert,endpoint,state)
                            SELECT ?,endpoint,'attempted' FROM push_subscription WHERE endpoint=?
                            ON CONFLICT DO NOTHING
                        """, (alert["id"], endpoint)).rowcount
                    if not claimed:
                        continue
                    try:
                        status = self.sender(json.loads(data), "jarvis-urgent")
                    except Exception:
                        continue
                    if status in (404, 410):
                        with db:
                            db.execute("DELETE FROM push_subscription WHERE endpoint=?", (endpoint,))
                    if status in (200, 201, 202, 204):
                        count += 1
                        with db:
                            db.execute("UPDATE push_attempt SET state='sent' WHERE alert=? AND endpoint=?",
                                       (alert["id"], endpoint))
        return count


def encrypted_sender(private_key, contact):
    """Construit le transport optionnel sans suivre de redirection ni de proxy."""
    import requests
    from pywebpush import WebPushException, webpush

    if not private_key or not isinstance(contact, str) or not contact.startswith("mailto:"):
        raise ValueError("Configuration VAPID incomplète")

    class DirectConnection(requests.Session):
        def post(self, url, **kwargs):
            return super().post(url, **{**kwargs, "allow_redirects": False})

    def send(subscription, payload):
        with DirectConnection() as session:
            session.trust_env = False
            try:
                result = webpush(subscription, data=payload, vapid_private_key=private_key,
                                 vapid_claims={"sub": contact}, timeout=5, ttl=120,
                                 requests_session=session)
            except WebPushException as error:
                if error.response is None:
                    return None
                result = error.response
            try:
                return result.status_code
            finally:
                result.close()

    return send


def configured_push(path, owner, config):
    key = config.get("JARVIS_PUSH_PUBLIC_KEY")
    if not key:
        return None, None
    if not re.fullmatch(r"[A-Za-z0-9_-]{87}", key):
        raise ValueError("Clé publique VAPID invalide")
    hosts = {host.strip().lower() for host in config.get("JARVIS_PUSH_HOSTS", "").split(",") if host.strip()}
    if not hosts or any(not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host) for host in hosts):
        raise ValueError("Hôtes ciblés Web Push requis")
    sender = encrypted_sender(config.get("JARVIS_PUSH_PRIVATE_KEY"), config.get("JARVIS_PUSH_CONTACT"))
    return PushInbox(path, owner, hosts, sender), key
