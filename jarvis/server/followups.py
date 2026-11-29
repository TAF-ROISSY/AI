"""Suivi local de fils Outlook, sans action dans la boîte de réception."""

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from uuid import uuid4


def valid_conversation(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_+/=-]{1,500}", value) is not None


class FollowUps:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS mail_followup (
                    id TEXT PRIMARY KEY, conversation TEXT NOT NULL,
                    title TEXT NOT NULL, observed_after INTEGER NOT NULL, due INTEGER NOT NULL,
                    completed INTEGER, checked INTEGER
                )
            """)
            columns = {column[1] for column in db.execute("PRAGMA table_info(mail_followup)")}
            if "checked" not in columns:
                db.execute("ALTER TABLE mail_followup ADD COLUMN checked INTEGER")

    def add(self, conversation, minutes, title, now):
        if (not valid_conversation(conversation) or type(minutes) is not int or not 0 <= minutes <= 10080
                or not isinstance(title, str) or not 1 <= len(title.strip()) <= 300):
            raise ValueError("Conversation, délai et objet du suivi requis")
        with closing(sqlite3.connect(self.path)) as db, db:
            identity = uuid4().hex
            db.execute("INSERT INTO mail_followup (id,conversation,title,observed_after,due) VALUES (?,?,?,?,?)",
                       (identity, conversation, title.strip(), now, now + minutes * 60))
        return identity

    def inspect(self, graph, claims, now, *, alert):
        if graph is None:
            return "Compte Outlook requis pour vérifier les réponses."
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("""
                SELECT id,conversation,title,observed_after,due FROM mail_followup
                WHERE completed IS NULL ORDER BY checked IS NOT NULL,checked,due,id LIMIT 6
            """).fetchall()
        lines = []
        for identity, conversation, title, start, due in rows[:5]:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("UPDATE mail_followup SET checked=? WHERE id=? AND completed IS NULL", (now, identity))
            try:
                page = graph.incoming_thread(claims, conversation, datetime.fromtimestamp(start, timezone.utc))
            except (RuntimeError, ValueError):
                lines.append(f"- {title} · Outlook indisponible")
                continue
            if page["items"]:
                with closing(sqlite3.connect(self.path)) as db, db:
                    db.execute("UPDATE mail_followup SET completed=? WHERE id=? AND completed IS NULL",
                               (now, identity))
                state = "Nouveau message reçu"
            elif page["truncated"]:
                state = "Résultat Outlook incomplet"
            elif due <= now:
                alert("outlook-followup", identity, "Réponse Outlook attendue : " + title, now)
                state = "Réponse attendue, échéance atteinte"
            else:
                state = "En attente"
            lines.append(f"- {title} · {state}")
        if len(rows) > 5:
            lines.append("D’autres suivis attendent une vérification.")
        return "\n".join(lines) or "Aucun suivi de réponse en cours."
