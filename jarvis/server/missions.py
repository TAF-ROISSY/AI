"""File persistante de missions locales. Les actions externes exigent un autre moteur."""

import sqlite3
from contextlib import closing
from uuid import uuid4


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
