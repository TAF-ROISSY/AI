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
