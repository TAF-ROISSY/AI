"""Registre local de réservations IA. Les montants sont en centimes d'euro."""

from contextlib import contextmanager
import json
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo


def alert_threshold(committed, limit):
    return max((level for level in (50, 75, 90, 100) if committed * 100 >= limit * level), default=0)


class BudgetExceeded(Exception):
    """Le coût maximal de l'appel dépasserait le plafond."""


class Budget:
    MONTHLY_LIMIT = 2_000
    TEST_LIMIT = 200

    def __init__(self, path, *, provider_limits=None):
        self.path = path
        self.validate_provider_limits(provider_limits)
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
            for name in ("provider", "model", "realm", "purpose", "mission_id", "connector"):
                if name not in columns:
                    db.execute(f"ALTER TABLE ai_usage ADD COLUMN {name} TEXT")
            db.execute("CREATE TABLE IF NOT EXISTS ai_provider_limit (provider TEXT PRIMARY KEY, monthly INTEGER NOT NULL)")
            if provider_limits is not None:
                db.execute("DELETE FROM ai_provider_limit")
                db.executemany("INSERT INTO ai_provider_limit VALUES (?, ?)", provider_limits.items())

    @classmethod
    def validate_provider_limits(cls, provider_limits):
        if provider_limits is not None and (not isinstance(provider_limits, dict) or any(
            provider not in {"openai", "anthropic", "gemini"} or type(amount) is not int
            or not 1 <= amount <= cls.MONTHLY_LIMIT for provider, amount in provider_limits.items()
        )):
            raise ValueError("Plafonds fournisseurs invalides")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, isolation_level=None)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def reserve(self, request_id, maximum, *, is_test=False, provider=None, model=None, realm=None, purpose=None, mission_id=None, connector=None):
        """Réserver avant tout appel externe. False interdit un deuxième appel."""
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("Identifiant de requête manquant")
        if type(maximum) is not int or maximum <= 0:
            raise ValueError("Réservation positive en centimes requise")
        if any(value is not None and (not isinstance(value, str) or not 1 <= len(value) <= 128)
               for value in (provider, model, purpose, mission_id, connector)) or realm not in (None, "personal", "work"):
            raise ValueError("Métadonnées budgétaires invalides")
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
            provider_limit = db.execute("SELECT monthly FROM ai_provider_limit WHERE provider=?", (provider,)).fetchone()
            if provider_limit is not None:
                used = db.execute("""
                    SELECT COALESCE(SUM(COALESCE(charged,reserved)),0)
                    FROM ai_usage WHERE month=? AND provider=?
                """, (month, provider)).fetchone()[0]
                if used + maximum > provider_limit[0]:
                    raise BudgetExceeded("Plafond mensuel du fournisseur atteint")
            if is_test:
                testing = db.execute("""
                    SELECT COALESCE(SUM(COALESCE(charged, reserved)), 0)
                    FROM ai_usage WHERE is_test = 1
                """).fetchone()[0]
                if testing + maximum > self.TEST_LIMIT:
                    raise BudgetExceeded("Plafond des premiers tests atteint")
            db.execute("""
                INSERT INTO ai_usage (request_id,month,is_test,reserved,charged,provider,model,realm,purpose,mission_id,connector)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?)
            """, (request_id, month, int(is_test), maximum, provider, model, realm, purpose, mission_id, connector))
        return True

    def overview(self, *, now=None):
        paris = ZoneInfo("Europe/Paris")
        month = (datetime.now(paris) if now is None else datetime.fromtimestamp(now, paris)).strftime("%Y-%m")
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
            by_purpose = db.execute("""
                SELECT realm,purpose,SUM(COALESCE(charged,0)),
                       SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END)
                FROM ai_usage WHERE month=? GROUP BY realm,purpose ORDER BY realm,purpose
            """, (month,)).fetchall()
            by_mission = db.execute("""
                SELECT mission_id,SUM(COALESCE(charged,0)) AS paid,
                       SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END) AS held
                FROM ai_usage WHERE month=? AND mission_id IS NOT NULL GROUP BY mission_id
                ORDER BY paid + held DESC, mission_id LIMIT 26
            """, (month,)).fetchall()
            by_connector = db.execute("""
                SELECT connector, SUM(COALESCE(charged,0)),
                       SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END)
                FROM ai_usage WHERE month=? GROUP BY connector ORDER BY connector
            """, (month,)).fetchall()
            by_provider = db.execute("""
                SELECT lim.provider,lim.monthly,COALESCE(SUM(COALESCE(u.charged,u.reserved)),0)
                FROM ai_provider_limit lim LEFT JOIN ai_usage u ON u.provider=lim.provider AND u.month=?
                GROUP BY lim.provider,lim.monthly ORDER BY lim.provider
            """, (month,)).fetchall()

        return {
            "month": month, "currency": "EUR", "monthly_limit_cents": self.MONTHLY_LIMIT,
            "monthly_alert_percent": alert_threshold(monthly, self.MONTHLY_LIMIT),
            "test_alert_percent": alert_threshold(testing, self.TEST_LIMIT),
            "test_limit_cents": self.TEST_LIMIT, "monthly_committed_cents": monthly,
            "test_committed_cents": testing, "monthly_pending_cents": pending,
            "monthly_remaining_cents": max(0, self.MONTHLY_LIMIT - monthly),
            "test_remaining_cents": max(0, self.TEST_LIMIT - testing),
            "by_purpose": [{"realm": realm, "purpose": purpose, "charged_cents": paid, "pending_cents": held}
                           for realm, purpose, paid, held in by_purpose],
            "by_mission": [{"mission_id": mission_id, "charged_cents": paid, "pending_cents": held}
                           for mission_id, paid, held in by_mission[:25]],
            "missions_truncated": len(by_mission) > 25,
            "by_connector": [{"connector": connector, "charged_cents": paid, "pending_cents": held}
                             for connector, paid, held in by_connector],
            "provider_limits": [{"provider": provider, "limit_cents": limit, "committed_cents": used,
                                 "remaining_cents": max(0, limit - used)}
                                for provider, limit, used in by_provider],
            "by_model": [{"provider": provider, "model": model, "charged_cents": paid, "pending_cents": held}
                         for provider, model, paid, held in breakdown],
        }

    def publish_alerts(self, now, ingest_alert):
        status = self.overview(now=now)
        month = status["month"]
        scopes = [
            (f"monthly:{month}", "Budget IA mensuel", status["monthly_alert_percent"]),
            ("test", "Budget des tests IA", status["test_alert_percent"]),
        ]
        for row in status["provider_limits"]:
            provider = row["provider"]
            scopes.append((f"provider:{provider}:{month}", f"Budget IA mensuel {provider}",
                           alert_threshold(row["committed_cents"], row["limit_cents"])))
        for key, label, level in scopes:
            if level:
                ingest_alert("ai-budget", f"{key}:{level}", f"{label} : seuil de {level} % atteint "
                             "(charges et réservations cumulées).", now, priority=2)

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



def configured_provider_limits(config):
    raw = config.get("JARVIS_PROVIDER_MONTHLY_LIMITS")
    if raw is None:
        return None
    try:
        limits = json.loads(raw)
    except ValueError:
        raise ValueError("Plafonds fournisseurs JSON invalides") from None
    if limits is None:
        raise ValueError("Un objet JSON est requis pour les plafonds fournisseurs")
    Budget.validate_provider_limits(limits)
    return limits
