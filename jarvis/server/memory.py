"""Mémoire textuelle locale. L'appelant détermine l'univers d'après la session autorisée."""

import math
import sqlite3
from contextlib import closing


class Memory:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY,
                    realm TEXT NOT NULL CHECK (realm IN ('personal', 'work')),
                    body TEXT NOT NULL,
                    source TEXT NOT NULL,
                    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (realm, body, source)
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS memory_revision (
                    id INTEGER PRIMARY KEY, note_id INTEGER NOT NULL REFERENCES memory(id) ON DELETE CASCADE,
                    realm TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL,
                    replaced_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def revise(self, realm, item_id, body, source):
        self._check_realm(realm)
        if not isinstance(body, str) or not isinstance(source, str):
            raise ValueError("Texte et provenance requis")
        body, source = body.strip(), source.strip()
        if not 1 <= len(body) <= 20000 or not 1 <= len(source) <= 200:
            raise ValueError("Texte ou provenance invalide")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT body, source FROM memory WHERE realm = ? AND id = ?",
                                  (realm, item_id)).fetchone()
            if previous is None:
                return False
            if previous == (body, source):
                return True
            db.execute("INSERT INTO memory_revision (note_id, realm, body, source) VALUES (?, ?, ?, ?)",
                       (item_id, realm, *previous))
            try:
                db.execute("UPDATE memory SET body = ?, source = ? WHERE realm = ? AND id = ?",
                           (body, source, realm, item_id))
            except sqlite3.IntegrityError:
                raise ValueError("Une note identique existe déjà") from None
        return True

    def history(self, realm, item_id):
        self._check_realm(realm)
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT body, source, replaced_at FROM memory_revision WHERE realm = ? AND note_id = ?
                ORDER BY id DESC LIMIT 25
            """, (realm, item_id))
            return [dict(row) for row in rows]

    @staticmethod
    def _check_realm(realm):
        if realm not in ("personal", "work"):
            raise ValueError("Univers de mémoire invalide")

    def remember(self, realm, body, source):
        self._check_realm(realm)
        body, source = body.strip(), source.strip()
        if not body or not source:
            raise ValueError("Texte et provenance requis")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT INTO memory (realm, body, source) VALUES (?, ?, ?)
                ON CONFLICT (realm, body, source) DO NOTHING
            """, (realm, body, source))
            return cursor.rowcount == 1

    def import_notes(self, realm, notes):
        """Valide l'ensemble avant toute écriture et conserve les provenances."""
        self._check_realm(realm)
        rows = []
        for note in notes:
            if not isinstance(note, dict) or set(note) != {"text", "source"}:
                raise ValueError("Chaque note doit contenir text et source")
            body, source = note["text"], note["source"]
            if (not isinstance(body, str) or not isinstance(source, str)
                    or not 1 <= len(body.strip()) <= 20000 or not 1 <= len(source.strip()) <= 200):
                raise ValueError("Note ou provenance invalide")
            rows.append((realm, body.strip(), source.strip()))
            if len(rows) > 1000:
                raise ValueError("Import limité à 1000 notes")
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.executemany("""
                INSERT INTO memory (realm, body, source) VALUES (?, ?, ?)
                ON CONFLICT (realm, body, source) DO NOTHING
            """, rows)
            return cursor.rowcount

    def search(self, realm, query="", *, limit=20):
        self._check_realm(realm)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Limite de recherche invalide")
        with closing(sqlite3.connect(self.path)) as db:
            db.create_function("casefold", 1, str.casefold, deterministic=True)
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT id, body, source, saved_at FROM memory
                WHERE realm = ? AND instr(casefold(body), ?) > 0
                ORDER BY id DESC LIMIT ?
            """, (realm, query.strip().casefold(), limit))
            return [dict(row) for row in rows]

    def semantic_search(self, realm, query, embed, *, limit=5, min_score=.25, batch=None, candidate_limit=250):
        """Recherche par similarité avec un moteur d'embeddings local injecté."""
        self._check_realm(realm)
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 2000:
            raise ValueError("Recherche invalide")
        if (type(limit) is not int or not 1 <= limit <= 25 or not 0 <= min_score <= 1
                or type(candidate_limit) is not int or not 1 <= candidate_limit <= 250):
            raise ValueError("Limites de recherche invalides")

        def normalized(vector):
            if (not isinstance(vector, (list, tuple)) or not 1 <= len(vector) <= 4096
                    or not all(type(value) in (float, int) and math.isfinite(value) for value in vector)):
                raise ValueError("Vecteur invalide")
            norm = math.hypot(*vector)
            return tuple(value / norm for value in vector) if norm else tuple(vector)

        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            candidates = db.execute("""
                SELECT id,body,source,saved_at FROM memory WHERE realm=? ORDER BY id DESC LIMIT ?
            """, (realm, candidate_limit + 1)).fetchall()
        needle = normalized(embed(query.strip()))
        results = []
        selected = candidates[:candidate_limit]
        for offset in range(0, len(selected), 16):
            rows = selected[offset:offset + 16]
            texts = [row["body"] for row in rows]
            vectors = batch(texts) if batch is not None else [embed(text) for text in texts]
            if len(vectors) != len(rows):
                raise ValueError("Nombre de vecteurs incompatible")
            for row, raw_vector in zip(rows, vectors):
                vector = normalized(raw_vector)
                if len(vector) != len(needle):
                    raise ValueError("Dimensions incompatibles")
                score = sum(x * y for x, y in zip(needle, vector))
                if score >= min_score:
                    results.append({**dict(row), "score": min(score, 1.0)})
        results.sort(key=lambda row: (-row["score"], -row["id"]))
        return {"items": results[:limit], "truncated": len(candidates) > candidate_limit}

    def export_notes(self, realm):
        """Itère sur un seul univers dans le format réimportable."""
        self._check_realm(realm)
        with closing(sqlite3.connect(self.path)) as db:
            for text, source in db.execute(
                "SELECT body, source FROM memory WHERE realm = ? ORDER BY id", (realm,)
            ):
                yield {"text": text, "source": source}

    def delete(self, realm, item_id):
        self._check_realm(realm)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            cursor = db.execute("DELETE FROM memory WHERE realm = ? AND id = ?", (realm, item_id))
            return cursor.rowcount == 1
