import io
import json
import platform
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jarvis.server.agent_cli import run


class NativeAgentTest(unittest.TestCase):
    def test_native_system_and_configured_folder(self):
        output, audit = io.StringIO(), io.StringIO()
        run(["system"], output=output, journal=audit)
        self.assertEqual(json.loads(output.getvalue())["system"], platform.system())
        self.assertEqual([json.loads(line)["event"] for line in audit.getvalue().splitlines()],
                         ["authorized", "completed"])
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "Dossier de recette.txt").touch()
            names = io.StringIO()
            run(["list", str(folder)], output=names, journal=io.StringIO())
            self.assertEqual(json.loads(names.getvalue()), ["Dossier de recette.txt"])
