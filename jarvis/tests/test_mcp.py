import unittest
from unittest.mock import Mock

from jarvis.server.mcp_stdio import Session


class McpTest(unittest.TestCase):
    def test_handshake_and_read_only_tools(self):
        missions = Mock()
        missions.list.return_value = [{"id": "test"}]
        connection = Session(missions)

        def send(method, params=None, notification=False):
            message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
            if not notification:
                message["id"] = 1
            return connection.dispatch(message)

        self.assertEqual(send("tools/list")["error"]["code"], -32000)
        self.assertEqual(send("initialize")["result"]["protocolVersion"], "2025-11-25")
        self.assertIsNone(send("notifications/initialized", notification=True))
        self.assertEqual(send("tools/list")["result"]["tools"][0]["name"], "missions_list")
        self.assertEqual(send("tools/call", {"name": "delete"})["error"]["code"], -32602)
        self.assertIn('"test"', send("tools/call", {"name": "missions_list"})["result"]["content"][0]["text"])
        missions.list.assert_called_once()

    def test_disabled_tool_is_hidden_and_denied(self):
        missions = Mock()
        connection = Session(missions, disabled={"missions_list"})
        connection.state = "ready"
        base = {"jsonrpc": "2.0", "id": 1}
        self.assertEqual(connection.dispatch({**base, "method": "tools/list"})["result"]["tools"], [])
        call = connection.dispatch({**base, "method": "tools/call", "params": {"name": "missions_list"}})
        self.assertEqual(call["error"]["code"], -32000)
        missions.list.assert_not_called()

    def test_stdio_process_can_initialize_and_list_local_missions(self):
        import json
        import subprocess
        import sys
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from jarvis.server.missions import Missions

        with TemporaryDirectory() as directory:
            database = Path(directory) / "db.sqlite"
            Missions(database).schedule("Vérifier le dossier", 100)
            messages = [
                {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                {"method": "notifications/initialized"},
                {"id": 2, "method": "tools/call", "params": {"name": "missions_list"}},
            ]
            source = "\n".join(json.dumps({"jsonrpc": "2.0", **message}) for message in messages)
            result = subprocess.run([sys.executable, "-m", "jarvis.server.mcp_stdio", "--database", str(database)],
                                    input=source + "\n", capture_output=True, text=True, timeout=5, check=True)
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual([reply["id"] for reply in replies], [1, 2])
            self.assertIn("Vérifier le dossier", replies[1]["result"]["content"][0]["text"])
            self.assertIn('"event": "completed"', result.stderr)

    def test_running_session_reads_persistent_policy_on_each_call(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from jarvis.server.connectors import ConnectorPolicy

        with TemporaryDirectory() as directory:
            database = Path(directory) / "policy.sqlite"
            policy = ConnectorPolicy(database)
            missions = Mock()
            missions.list.return_value = []
            connection = Session(missions, policy=policy)
            connection.state = "ready"
            base = {"jsonrpc": "2.0", "id": 1}
            listing = {**base, "method": "tools/list"}
            call = {**base, "method": "tools/call", "params": {"name": "missions_list"}}
            self.assertTrue(connection.dispatch(listing)["result"]["tools"])
            ConnectorPolicy(database).set_enabled("missions.list", False)
            self.assertEqual(connection.dispatch(listing)["result"]["tools"], [])
            self.assertEqual(connection.dispatch(call)["error"]["code"], -32000)
            missions.list.assert_not_called()
            ConnectorPolicy(database).set_enabled("missions.list", True)
            self.assertIn("result", connection.dispatch(call))
            locked = Session(missions, disabled={"missions_list"}, policy=policy)
            locked.state = "ready"
            self.assertEqual(locked.dispatch(call)["error"]["code"], -32000)
