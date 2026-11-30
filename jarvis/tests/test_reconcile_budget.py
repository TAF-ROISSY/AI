import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jarvis.server.budget import Budget
from jarvis.server.reconcile_budget import reconcile


class ReconcileBudgetTest(unittest.TestCase):
    def test_cli_reports_difference_pending_and_missing_statement_without_writing(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "usage.sqlite"
            budget = Budget(database)
            budget.reserve("confirmed", 30, provider="openai")
            budget.settle("confirmed", 20)
            budget.reserve("uncertain", 10, provider="openai")
            budget.reserve("missing", 8, provider="gemini")
            month = budget.overview()["month"]
            statement = Path(directory) / "statement.json"
            statement.write_text(json.dumps({"month": month, "currency": "EUR", "providers": {"openai": 22}}))
            before = database.read_bytes()
            command = [sys.executable, "-m", "jarvis.server.reconcile_budget",
                       "--database", str(database), "--statement", str(statement)]
            completed = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 1, completed.stderr)
            report = json.loads(completed.stdout)
            self.assertFalse(report["totals_match"])
            self.assertEqual(report["providers"], [
                {"provider": "gemini", "reported_cents": None, "charged_cents": 0,
                 "pending_cents": 8, "difference_cents": None},
                {"provider": "openai", "reported_cents": 22, "charged_cents": 20,
                 "pending_cents": 10, "difference_cents": 2},
            ])
            self.assertEqual(database.read_bytes(), before)
            budget.settle("uncertain", 2)
            budget.settle("missing", 0)
            statement.write_text(json.dumps({"month": month, "currency": "EUR",
                                             "providers": {"openai": 22, "gemini": 0}}))
            self.assertEqual(subprocess.run(command, capture_output=True, check=False).returncode, 0)

    def test_legacy_rows_are_unassigned_and_invalid_currency_is_rejected(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite"
            with sqlite3.connect(database) as db:
                db.execute("CREATE TABLE ai_usage (month TEXT, charged INTEGER, reserved INTEGER)")
                db.execute("INSERT INTO ai_usage VALUES ('2026-03', 12, 15)")
            statement = {"month": "2026-03", "currency": "EUR", "providers": {"openai": 0}}
            report = reconcile(database, statement)
            self.assertFalse(report["totals_match"])
            self.assertEqual(report["unassigned_charged_cents"], 12)
            with self.assertRaises(ValueError):
                reconcile(database, {**statement, "currency": "USD"})
