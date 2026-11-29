import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from jarvis.server.approvals import Approvals
from jarvis.server.connectors import Connectors, Operation
from jarvis.server.owner import Owner


class ApprovalsTest(unittest.TestCase):
    def test_owner_and_single_execution(self):
        with TemporaryDirectory() as directory:
            run = Mock(return_value="fait")
            operations = Connectors({"draft.prepare": Operation("draft", run)}, Mock())
            store = Approvals(Path(directory) / "db.sqlite", Owner("issuer", "me"), operations)
            identity, rights = {"iss": "issuer", "sub": "me"}, {"draft"}
            action = store.propose(identity, "draft.prepare", {"text": "immutable"}, 100, permissions=rights)
            with self.assertRaises(PermissionError):
                store.approve({"iss": "issuer", "sub": "other"}, action, 1, permissions=rights)
            self.assertEqual(store.get(identity, action)["state"], "pending")

            def execute(_):
                try:
                    return store.approve(identity, action, 1, permissions=rights)
                except ValueError:
                    return "déjà traité"

            with ThreadPoolExecutor(max_workers=2) as workers:
                self.assertEqual(set(workers.map(execute, range(2))), {"fait", "déjà traité"})
            run.assert_called_once_with({"text": "immutable"})

    def test_uncertain_action_can_be_reconciled_without_reexecution(self):
        with TemporaryDirectory() as directory:
            run = Mock(side_effect=TimeoutError())
            store = Approvals(Path(directory) / "db.sqlite", Owner("issuer", "me"),
                              Connectors({"draft.prepare": Operation("draft", run)}, Mock()))
            identity, rights = {"iss": "issuer", "sub": "me"}, {"draft"}
            action = store.propose(identity, "draft.prepare", {}, 100, permissions=rights)
            with self.assertRaises(TimeoutError):
                store.approve(identity, action, 1, permissions=rights)
            self.assertEqual(store.get(identity, action)["state"], "uncertain")
            self.assertTrue(store.reconcile(identity, action, happened=False, evidence="Vérification manuelle"))
            self.assertEqual(store.get(identity, action)["state"], "not_executed")
            with self.assertRaises(ValueError):
                store.approve(identity, action, 2, permissions=rights)
            run.assert_called_once()
