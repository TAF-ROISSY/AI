"""Registre local de réservations IA. Les montants sont en centimes d'euro."""

from contextlib import contextmanager
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo


class BudgetExceeded(Exception):
    """Le coût maximal de l'appel dépasserait le plafond."""


class Budget:
    MONTHLY_LIMIT = 2_000
    TEST_LIMIT = 200

    def __init__(self, path):
        self.path = path
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS ai_usage (
                    request_id TEXT PRIMARY KEY,
                    month TEXT NOT NULL,
                    is_test INTEGER NOT NULL,
                    reserved INTEGER NOT NULL,
                    charged INTEGER
                )
            """)
            columns = {column[1] for column in db.execute("PRAGMA table_info(ai_usage)")}
            for name in ("provider", "model"):
                if name not in columns:
                    db.execute(f"ALTER TABLE ai_usage ADD COLUMN {name} TEXT")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, isolation_level=None)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def reserve(self, request_id, maximum, *, is_test=False, provider=None, model=None):
        """Réserver avant tout appel externe. False interdit un deuxième appel."""
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("Identifiant de requête manquant")
        if type(maximum) is not int or maximum <= 0:
            raise ValueError("Réservation positive en centimes requise")
        if any(value is not None and (not isinstance(value, str) or not 1 <= len(value) <= 128)
               for value in (provider, model)):
            raise ValueError("Fournisseur ou modèle invalide")
        month = datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m")
        with self._connect() as db:
            if db.execute("SELECT 1 FROM ai_usage WHERE request_id = ?", (request_id,)).fetchone():
                return False
            monthly = db.execute("""
                SELECT COALESCE(SUM(COALESCE(charged, reserved)), 0)
                FROM ai_usage WHERE month = ?
            """, (month,)).fetchone()[0]
            if monthly + maximum > self.MONTHLY_LIMIT:
                raise BudgetExceeded("Plafond IA mensuel atteint")
            if is_test:
                testing = db.execute("""
                    SELECT COALESCE(SUM(COALESCE(charged, reserved)), 0)
                    FROM ai_usage WHERE is_test = 1
                """).fetchone()[0]
                if testing + maximum > self.TEST_LIMIT:
                    raise BudgetExceeded("Plafond des premiers tests atteint")
            db.execute("""
                INSERT INTO ai_usage (request_id,month,is_test,reserved,charged,provider,model)
                VALUES (?, ?, ?, ?, NULL, ?, ?)
            """, (request_id, month, int(is_test), maximum, provider, model))
        return True

    def overview(self):
        month = datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m")
        with self._connect() as db:
            monthly, testing, pending = db.execute("""
                SELECT
                    COALESCE(SUM(CASE WHEN month = ? THEN COALESCE(charged, reserved) END), 0),
                    COALESCE(SUM(CASE WHEN is_test = 1 THEN COALESCE(charged, reserved) END), 0),
                    COALESCE(SUM(CASE WHEN month = ? AND charged IS NULL THEN reserved END), 0)
                FROM ai_usage
            """, (month, month)).fetchone()
            breakdown = db.execute("""
                SELECT provider, model, SUM(COALESCE(charged,0)),
                       SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END)
                FROM ai_usage WHERE month=? GROUP BY provider, model ORDER BY provider, model
            """, (month,)).fetchall()
        def threshold(committed, limit):
            return max((level for level in (50, 75, 90, 100) if committed * 100 >= limit * level), default=0)

        return {
            "month": month, "currency": "EUR", "monthly_limit_cents": self.MONTHLY_LIMIT,
            "monthly_alert_percent": threshold(monthly, self.MONTHLY_LIMIT),
            "test_alert_percent": threshold(testing, self.TEST_LIMIT),
            "test_limit_cents": self.TEST_LIMIT, "monthly_committed_cents": monthly,
            "test_committed_cents": testing, "monthly_pending_cents": pending,
            "monthly_remaining_cents": max(0, self.MONTHLY_LIMIT - monthly),
            "test_remaining_cents": max(0, self.TEST_LIMIT - testing),
            "by_model": [{"provider": provider, "model": model, "charged_cents": paid, "pending_cents": held}
                         for provider, model, paid, held in breakdown],
        }

    def settle(self, request_id, charged):
        """Comptabiliser le coût confirmé. Un résultat incertain reste réservé."""
        if type(charged) is not int or charged < 0:
            raise ValueError("Coût positif ou nul en centimes requis")
        with self._connect() as db:
            row = db.execute("""
                SELECT reserved, charged FROM ai_usage WHERE request_id = ?
            """, (request_id,)).fetchone()
            if row is None:
                raise KeyError(request_id)
            reserved, previous = row
            if previous is not None and previous != charged:
                raise ValueError("Coût déjà comptabilisé")
            db.execute("UPDATE ai_usage SET charged = ? WHERE request_id = ?", (charged, request_id))
        return charged <= reserved
