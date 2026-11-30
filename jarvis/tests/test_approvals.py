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

    def test_interrupted_process_is_recoverable_without_replay(self):
        import subprocess
        import sys

        with TemporaryDirectory() as directory:
            database = Path(directory) / "db.sqlite"
            run = Mock()
            identity, rights = {"iss": "issuer", "sub": "me"}, {"draft"}
            store = Approvals(database, Owner("issuer", "me"),
                              Connectors({"draft.prepare": Operation("draft", run)}, Mock()))
            action = store.propose(identity, "draft.prepare", {}, 100, permissions=rights)
            crashed = subprocess.run([sys.executable, "-B", "-c", """
import os
import sys
from jarvis.server.approvals import Approvals
from jarvis.server.connectors import Connectors, Operation
from jarvis.server.owner import Owner

registry = Connectors({"draft.prepare": Operation("draft", lambda _: os._exit(37))}, lambda *_: None)
store = Approvals(sys.argv[1], Owner("issuer", "me"), registry)
store.approve({"iss": "issuer", "sub": "me"}, sys.argv[2], 1, permissions={"draft"})
""", str(database), action], timeout=5)
            self.assertEqual(crashed.returncode, 37)
            self.assertEqual(store.get(identity, action)["state"], "running")
            command = [sys.executable, "-B", "-m", "jarvis.server.recover_approval",
                       "--database", str(database), "--action", action]
            missing_confirmation = subprocess.run(command, capture_output=True, timeout=5)
            self.assertEqual(missing_confirmation.returncode, 2)
            recovered = subprocess.run([*command, "--executor-stopped"], capture_output=True, timeout=5)
            self.assertEqual(recovered.returncode, 0, recovered.stderr)
            self.assertEqual(store.get(identity, action)["state"], "uncertain")
            with self.assertRaises(ValueError):
                store.approve(identity, action, 2, permissions=rights)
            self.assertTrue(store.reconcile(identity, action, happened=False, evidence="Journal contrôlé"))
            run.assert_not_called()

    def test_todo_creation_requires_owner_confirmation_and_uses_fixed_list(self):
        import io
        import json
        import threading
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen

        from jarvis.server.executive import Executive
        from jarvis.server.microsoft import Microsoft
        from jarvis.server.preview import PREVIEW_OWNER, make_server

        graph_owner = Owner(PREVIEW_OWNER["iss"], PREVIEW_OWNER["sub"])
        opener = Mock()
        opener.open.return_value = io.BytesIO(b'{"id":"task-fixture"}')
        graph = Microsoft(graph_owner, lambda: "todo-fixture", opener=opener)
        executive = Executive(graph, "private-list=", todo_write=True)
        with TemporaryDirectory() as directory:
            with make_server(0, "approval-fixture", Path(directory) / "db.sqlite", executive=executive) as server:
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    base = f"http://127.0.0.1:{server.server_port}/api/v1"

                    def post(path, data, key="approval-fixture"):
                        request = Request(base + path, data=json.dumps(data).encode(),
                                          headers={"X-Jarvis-Key": key, "Content-Type": "application/json"})
                        with urlopen(request, timeout=2) as response:
                            return json.load(response)

                    draft = post("/chat", {"message": "/proposer-tache Appeler le dépôt"})
                    action = draft["pending_actions"][0]
                    self.assertIn("Appeler le dépôt", action["summary"])
                    opener.open.assert_not_called()
                    path = f"/actions/{action['id']}/confirm"
                    with self.assertRaises(HTTPError) as forbidden:
                        post(path, {}, key="bad")
                    self.assertEqual(forbidden.exception.code, 401)
                    opener.open.assert_not_called()
                    self.assertEqual(post(path, {}), {"task_id": "task-fixture"})
                    with self.assertRaises(HTTPError) as duplicate:
                        post(path, {})
                    self.assertEqual(duplicate.exception.code, 409)
                    opener.open.assert_called_once()
                    graph_request = opener.open.call_args.args[0]
                    self.assertEqual(graph_request.get_method(), "POST")
                    self.assertEqual(graph_request.full_url,
                                     "https://graph.microsoft.com/v1.0/me/todo/lists/private-list%3D/tasks")
                    self.assertEqual(json.loads(graph_request.data), {"title": "Appeler le dépôt"})
                finally:
                    server.shutdown()
                    thread.join()
