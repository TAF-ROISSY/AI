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

    def test_owner_can_review_and_reconcile_uncertain_action_over_http(self):
        import json
        import threading
        import time
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen
        from unittest.mock import patch

        from jarvis.server.preview import PREVIEW_OWNER, make_server

        with TemporaryDirectory() as directory:
            with make_server(0, "approval-fixture", Path(directory) / "db.sqlite") as server:
                now = int(time.time())
                rights = {"missions:write"}
                action = server.approvals.propose(
                    PREVIEW_OWNER, "missions.schedule", {"detail": "Payload privé", "due": now},
                    now + 60, permissions=rights,
                )
                with patch.object(server.connectors, "invoke", side_effect=TimeoutError()) as submit:
                    with self.assertRaises(TimeoutError):
                        server.approvals.approve(PREVIEW_OWNER, action, now, permissions=rights)
                    thread = threading.Thread(target=server.serve_forever)
                    thread.start()
                    try:
                        base = f"http://127.0.0.1:{server.server_port}/api/v1/actions"

                        def request(path="", data=None, key="approval-fixture"):
                            body = None if data is None else json.dumps(data).encode()
                            headers = {"X-Jarvis-Key": key, "Content-Type": "application/json"}
                            with urlopen(Request(base + path, data=body, headers=headers), timeout=2) as response:
                                return json.load(response)

                        listing = request()
                        self.assertEqual(listing, [
                            {"id": action, "operation": "missions.schedule", "expires": now + 60, "state": "uncertain"}
                        ])
                        path = f"/{action}/reconcile"
                        with self.assertRaises(HTTPError) as forbidden:
                            request(path, {}, key="bad")
                        self.assertEqual(forbidden.exception.code, 401)
                        evidence = {"happened": False, "evidence": "Relevé de recette"}
                        self.assertTrue(request(path, evidence)["reconciled"])
                        self.assertEqual(request(), [])
                        with self.assertRaises(HTTPError) as duplicate:
                            request(path, evidence)
                        self.assertEqual(duplicate.exception.code, 409)
                        submit.assert_called_once()
                    finally:
                        server.shutdown()
                        thread.join()
