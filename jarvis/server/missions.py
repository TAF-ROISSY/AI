"""File persistante de missions locales. Les actions externes exigent un autre moteur."""

import hashlib
import json
import sqlite3
from contextlib import closing
from uuid import uuid4


def external_alert_id(source, event_id):
    return "external-" + hashlib.sha256(json.dumps([source, event_id]).encode()).hexdigest()


class Missions:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS mission (
                    id TEXT PRIMARY KEY, detail TEXT NOT NULL, due INTEGER NOT NULL,
                    priority INTEGER NOT NULL, state TEXT NOT NULL,
                    finished INTEGER, read_at INTEGER
                )
            """)

            columns = {column[1] for column in db.execute("PRAGMA table_info(mission)")}
            if "repeat_seconds" not in columns:
                db.execute("ALTER TABLE mission ADD COLUMN repeat_seconds INTEGER")
            db.execute("CREATE INDEX IF NOT EXISTS mission_queue ON mission(state, due)")

    def record_host_health(self, failed_checks, now):
        """Publie les transitions de supervision en une seule transaction."""
        failed = ", ".join(sorted(failed_checks))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS host_health (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1), failed TEXT NOT NULL
                )
            """)
            previous = db.execute("SELECT failed FROM host_health WHERE singleton=1").fetchone()
            if failed == (previous[0] if previous else ""):
                return False
            db.execute("""
                INSERT INTO host_health VALUES (1, ?)
                ON CONFLICT(singleton) DO UPDATE SET failed=excluded.failed
            """, (failed,))
            detail = f"Supervision JARVIS : contrôles en échec ({failed})." if failed else (
                "Supervision JARVIS : contrôles rétablis."
            )
            db.execute("""
                INSERT INTO mission (id, detail, due, priority, state, finished)
                VALUES (?, ?, ?, ?, 'done', ?)
            """, (uuid4().hex, detail, now, 2, now))
            return True

    def schedule(self, detail, due, priority=2, *, repeat_seconds=None):
        detail = detail.strip()
        if not detail or len(detail) > 500:
            raise ValueError("Mission vide ou trop longue")
        if type(due) is not int or type(priority) is not int or not 0 <= priority <= 4:
            raise ValueError("Date ou priorité invalide")
        if repeat_seconds is not None and (
            type(repeat_seconds) is not int or not 60 <= repeat_seconds <= 604800
        ):
            raise ValueError("Intervalle de répétition invalide")
        mission_id = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO mission VALUES (?, ?, ?, ?, 'scheduled', NULL, NULL, ?)",
                       (mission_id, detail, due, priority, repeat_seconds))
        return mission_id

    def tick(self, now, limit=25):
        """Publie les rappels dus dans le fil et marque la mission terminée atomiquement."""
        if type(now) is not int or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Date ou limite invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            due = db.execute("""
                SELECT id, detail, due, priority, repeat_seconds FROM mission WHERE state = 'scheduled' AND due <= ?
                ORDER BY priority, due, id LIMIT ?
            """, (now, limit)).fetchall()
            db.executemany("UPDATE mission SET state = 'done', finished = ? WHERE id = ?",
                           [(now, mission_id) for mission_id, *_ in due])
            for _, detail, planned, priority, repeat in due:
                if repeat is not None:
                    next_due = planned + ((now - planned) // repeat + 1) * repeat
                    db.execute("INSERT INTO mission VALUES (?, ?, ?, ?, 'scheduled', NULL, NULL, ?)",
                               (uuid4().hex, detail, next_due, priority, repeat))
        return len(due)

    def ingest_alert(self, source, event_id, detail, now, priority=2):
        if not all(isinstance(value, str) and 1 <= len(value.strip()) <= 200
                   for value in (source, event_id)):
            raise ValueError("Source ou référence d’alerte invalide")
        if (not isinstance(detail, str) or not 1 <= len(detail.strip()) <= 500
                or type(now) is not int or type(priority) is not int or not 0 <= priority <= 4):
            raise ValueError("Alerte invalide")
        key = external_alert_id(source, event_id)
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""
                INSERT INTO mission (id, detail, due, priority, state, finished)
                VALUES (?, ?, ?, ?, 'done', ?) ON CONFLICT (id) DO NOTHING
            """, (key, detail.strip(), now, priority, now))
            return key, result.rowcount == 1

    def exists(self, mission_id):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT 1 FROM mission WHERE id = ?", (mission_id,)).fetchone() is not None

    def list(self, *, inbox=False):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            if inbox:
                rows = db.execute("""
                    SELECT * FROM mission WHERE state = 'done' AND read_at IS NULL
                    ORDER BY finished DESC, priority, due, id LIMIT 25
                """)
            else:
                rows = db.execute("SELECT * FROM mission ORDER BY due DESC, id LIMIT 25")
            return [dict(row) for row in rows]

    def night_count(self, start, end, *, exclude):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""
                SELECT COUNT(*) FROM mission WHERE state='done' AND finished>=? AND finished<? AND id<>?
            """, (start, end, exclude)).fetchone()[0]

    def night_report(self, start, end):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT id, detail, finished FROM mission
                WHERE state='done' AND finished>=? AND finished<?
                ORDER BY finished DESC, id LIMIT 25
            """, (start, end))
            return [dict(row) for row in rows]

    def mark_read(self, mission_id, now):
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""
                UPDATE mission SET read_at = COALESCE(read_at, ?)
                WHERE id = ? AND state = 'done'
            """, (now, mission_id))
            return result.rowcount == 1

    def cancel(self, mission_id):
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("""
                UPDATE mission SET state = 'cancelled' WHERE id = ? AND state = 'scheduled'
            """, (mission_id,))
            return result.rowcount == 1
