import json
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from jarvis.server.preview import make_server
from jarvis.server.routing import Route


class PreviewTest(unittest.TestCase):
    def test_client_and_authenticated_persistent_memory_over_http(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "memory.sqlite"

            class EmbeddingsFixture:
                def __call__(self, _):
                    return [1, 0]

                def batch(self, texts):
                    return [[1, 0] if "Claude" in text else [0, 1] for text in texts]

            def run(action):
                fake = Route("openai", "test-model", frozenset({"personal"}), 50,
                             lambda _, prompt: (prompt.upper(), 25), connector="openai.responses")
                other = Route("anthropic", "test-claude", frozenset({"personal"}), 50,
                              lambda _, prompt: (prompt.lower(), 20), connector="anthropic.messages")
                with make_server(0, "test-key", database, routes=[fake, other], embeddings=EmbeddingsFixture(), provider_limits={"openai": 200}) as server:
                    thread = threading.Thread(target=server.serve_forever)
                    thread.start()
                    try:
                        action(f"http://127.0.0.1:{server.server_port}")
                    finally:
                        server.shutdown()
                        thread.join()

            def request(base, path, message=None, key="test-key", bearer=None):
                body = None if message is None else json.dumps({"message": message}).encode()
                headers = {"X-Jarvis-Key": key, "Content-Type": "application/json"}
                if bearer is not None:
                    headers["Authorization"] = "Bearer " + bearer
                with urlopen(Request(base + path, data=body, headers=headers), timeout=2) as result:
                    return result.read()

            saved_session = []

            def write(base):
                self.assertIn(b'id="reactor"', request(base, "/jarvis/"))
                with self.assertRaises(HTTPError) as forbidden:
                    urlopen(Request(base + "/health", headers={"Host": "external.invalid"}), timeout=2)
                self.assertEqual(forbidden.exception.code, 403)
                self.assertEqual(json.loads(request(base, "/health"))["version"], "recette-locale")
                self.assertEqual(json.loads(request(base, "/api/v1/actions")), [])
                token = json.loads(request(base, "/api/v1/auth/session", ""))["token"]
                self.assertEqual(json.loads(request(base, "/api/v1/actions", key="", bearer=token)), [])
                self.assertTrue(json.loads(request(base, "/api/v1/auth/session/revoke", "", key="", bearer=token))["revoked"])
                with self.assertRaises(HTTPError) as revoked:
                    request(base, "/api/v1/actions", bearer=token)
                self.assertEqual(revoked.exception.code, 401)
                self.assertEqual(json.loads(request(base, "/api/v1/budget"))["monthly_remaining_cents"], 2000)
                self.assertEqual(json.loads(request(base, "/api/v1/connectors")), {"operations": ["missions.list"]})
                result = json.loads(request(base, "/api/v1/connectors/missions.list", ""))
                self.assertEqual(result["items"], [])
                policy = "/api/v1/connectors/policy"
                disabled = {"operation": "missions.list", "enabled": False}
                def update_policy_at(path, body, key="test-key"):
                    change = Request(base + path, data=json.dumps(body).encode(),
                                     headers={"X-Jarvis-Key": key, "Content-Type": "application/json"})
                    with urlopen(change, timeout=2) as response:
                        return json.load(response)

                with self.assertRaises(HTTPError) as forbidden:
                    update_policy_at(policy, disabled, key="bad")
                self.assertEqual(forbidden.exception.code, 401)
                self.assertEqual(update_policy_at(policy, disabled), disabled)
                self.assertEqual(json.loads(request(base, "/api/v1/connectors")), {"operations": []})
                with self.assertRaises(HTTPError) as blocked:
                    request(base, "/api/v1/connectors/missions.list", "")
                self.assertEqual(blocked.exception.code, 403)
                update_policy_at(policy, {**disabled, "enabled": True})
                self.assertEqual(json.loads(request(base, "/api/v1/connectors/missions.list", ""))["items"], [])
                scoped = json.loads(request(base, "/api/v1/auth/connector-session", ""))
                self.assertEqual(scoped["scope"], "missions:read")
                token = scoped["token"]
                self.assertEqual(json.loads(request(base, "/api/v1/connectors", key="", bearer=token)),
                                 {"operations": ["missions.list"]})
                self.assertEqual(json.loads(request(base, "/api/v1/connectors/missions.list", "", key="", bearer=token)),
                                 {"items": []})
                for private in ("/api/v1/budget", "/api/v1/missions", "/api/v1/connectors/policy"):
                    with self.assertRaises(HTTPError) as denied:
                        request(base, private, key="", bearer=token)
                    self.assertEqual(denied.exception.code, 401)
                self.assertTrue(json.loads(request(base, "/api/v1/auth/session/revoke", "", key="", bearer=token))["revoked"])
                with self.assertRaises(HTTPError) as withdrawn:
                    request(base, "/api/v1/connectors", key="", bearer=token)
                self.assertEqual(withdrawn.exception.code, 401)
                managed = json.loads(request(base, "/api/v1/auth/connector-session", ""))
                management = "/api/v1/auth/connector-sessions"
                self.assertEqual(json.loads(request(base, management)), {"items": [
                    {"reference": managed["reference"], "expires": managed["expires"]}
                ]})
                with self.assertRaises(HTTPError) as scope_denied:
                    request(base, management, key="", bearer=managed["token"])
                self.assertEqual(scope_denied.exception.code, 401)
                self.assertTrue(update_policy_at(
                    management + "/revoke", {"reference": managed["reference"]}
                )["revoked"])
                self.assertEqual(json.loads(request(base, management)), {"items": []})
                with self.assertRaises(HTTPError) as managed_revoked:
                    request(base, "/api/v1/connectors", key="", bearer=managed["token"])
                self.assertEqual(managed_revoked.exception.code, 401)



                with self.assertRaises(HTTPError) as rejected:
                    request(base, "/api/v1/chat", "/noter Refusée", key="bad")
                self.assertEqual(rejected.exception.code, 401)
                with self.assertRaises(HTTPError) as private:
                    request(base, "/jarvis/server/preview.py")
                self.assertEqual(private.exception.code, 404)
                result = json.loads(request(base, "/api/v1/chat", "/noter Point Claude"))
                self.assertEqual(result["reply"], "Note enregistrée.")
                briefing = json.loads(request(base, "/api/v1/chat", "/briefing"))
                self.assertEqual(briefing["reply"], "Aucun compte de briefing configuré.")
                draft = json.loads(request(base, "/api/v1/chat", "/brouillon Merci pour le dossier"))
                self.assertIn("Merci pour le dossier", draft["reply"])
                self.assertEqual(draft["pending_actions"], [])
                saved = json.loads(request(base, "/api/v1/chat", "/suivre-reponse fixture= 10 Mon dossier"))
                self.assertTrue(saved["reply"].startswith("Suivi Outlook enregistré"))
                reply_status = json.loads(request(base, "/api/v1/chat", "/reponses"))
                self.assertIn("Compte Outlook requis", reply_status["reply"])
                reminders = json.loads(request(base, "/api/v1/chat", "/rappels-agenda"))
                self.assertEqual(reminders["reply"], "0 nouveau(x) rappel(s) de rendez-vous.")
                saved_session.append(result["session_id"])
                matches = json.loads(request(base, "/api/v1/chat", "/chercher-sens assistant"))
                self.assertIn("Point Claude", matches["reply"])
                request(base, "/api/v1/chat", "/fait ville Paris")
                proposed = json.loads(request(base, "/api/v1/chat", "/fait ville Lyon"))
                self.assertIn("Valeur en conflit", proposed["reply"])
                warnings = json.loads(request(base, "/api/v1/chat", "/contradictions"))
                self.assertIn("Paris → Lyon", warnings["reply"])
                decision = json.loads(request(base, "/api/v1/chat", "/adopter-fait " + proposed["reply"].split()[-1]))
                self.assertEqual(decision["reply"], "Décision enregistrée.")
                result = json.loads(request(base, "/api/v1/chat", "/rappel 0 Rappel de recette"))
                self.assertIn("Rappel planifié.", result["reply"])
                mission_id = result["reply"].split()[-1]
                prefix = "/mission " + mission_id + " "
                with self.assertRaises(HTTPError) as unknown:
                    request(base, "/api/v1/chat", "/mission absente /ia openai bonjour")
                self.assertEqual(unknown.exception.code, 404)
                self.assertEqual(json.loads(request(base, "/api/v1/budget"))["test_remaining_cents"], 200)
                answer = json.loads(request(base, "/api/v1/chat", prefix + "/ia openai bonjour"))
                self.assertEqual((answer["model"], answer["reply"]), ("test-model", "BONJOUR"))
                self.assertEqual(json.loads(request(base, "/api/v1/budget"))["test_remaining_cents"], 175)
                comparison = json.loads(request(base, "/api/v1/chat", "/comparer openai anthropic Bonjour"))
                self.assertEqual(comparison["reply"], "openai : BONJOUR\n\nanthropic : bonjour")
                revised = json.loads(request(base, "/api/v1/chat", prefix + "/collaborer openai anthropic Vérifie ma demande"))
                self.assertTrue(revised["reply"].startswith("Réponse relue."))
                self.assertEqual(revised["model"], "test-claude")
                ledger = json.loads(request(base, "/api/v1/budget"))
                self.assertEqual(ledger["by_connector"], [
                    {"connector": "anthropic.messages", "charged_cents": 40, "pending_cents": 0},
                    {"connector": "openai.responses", "charged_cents": 75, "pending_cents": 0},
                ])
                self.assertEqual(ledger["provider_limits"][0]["remaining_cents"], 125)
                self.assertEqual({row["purpose"]: row["charged_cents"] for row in ledger["by_purpose"]},
                                 {"dialogue": 25, "comparison": 45, "collaboration": 45})
                self.assertEqual(ledger["by_mission"], [
                    {"mission_id": mission_id, "charged_cents": 70, "pending_cents": 0}
                ])
                self.assertFalse(ledger["missions_truncated"])
                proposed = json.loads(request(base, "/api/v1/chat", "/proposer-rappel 60 Valider"))
                action_id = proposed["pending_actions"][0]["id"]
                before = json.loads(request(base, "/api/v1/connectors/missions.list", ""))["items"]
                self.assertNotIn("Valider", {item["detail"] for item in before})
                details = f"/api/v1/actions/{action_id}"
                with self.assertRaises(HTTPError) as hidden:
                    request(base, details, key="")
                self.assertEqual(hidden.exception.code, 401)
                pending = json.loads(request(base, details))
                self.assertEqual(pending["id"], action_id)
                self.assertIn("Valider", pending["summary"])
                self.assertIn("Paris", pending["summary"])
                path = f"{details}/confirm"
                with self.assertRaises(HTTPError) as unauthorized:
                    request(base, path, "", key="invalid")
                self.assertEqual(unauthorized.exception.code, 401)
                mission = json.loads(request(base, path, ""))["mission_id"]
                second_device = json.loads(request(base, "/api/v1/auth/session", ""))["token"]
                items = json.loads(request(base, "/api/v1/missions", key="", bearer=second_device))["items"]
                shared = next(item for item in items if item["id"] == mission)
                self.assertEqual((shared["detail"], shared["state"]), ("Valider", "scheduled"))
                with self.assertRaises(HTTPError) as forbidden:
                    request(base, "/api/v1/missions", key="")
                self.assertEqual(forbidden.exception.code, 401)
                with self.assertRaises(HTTPError) as replay:
                    request(base, path, "")
                self.assertEqual(replay.exception.code, 409)
                with self.assertRaises(HTTPError) as closed:
                    request(base, details)
                self.assertEqual(closed.exception.code, 404)

            def read(base):
                history = json.loads(request(base, "/api/v1/sessions/" + saved_session[0]))["items"]
                self.assertEqual(history[0]["message"], "/noter Point Claude")
                result = json.loads(request(base, "/api/v1/chat", "/chercher claude"))
                self.assertEqual(result["reply"], "Point Claude")
                notes = json.loads(request(base, "/api/v1/chat", "/notes Claude"))
                reference = notes["reply"].split(" · ")[0]
                corrected = json.loads(request(base, "/api/v1/chat", f"/corriger-note {reference} Point corrigé"))
                self.assertEqual(corrected["reply"], "Note corrigée.")
                result = json.loads(request(base, "/api/v1/chat", "/chercher corrigé"))
                self.assertEqual(result["reply"], "Point corrigé")
                result = json.loads(request(base, "/api/v1/chat", "/alertes"))
                self.assertIn("Rappel de recette", result["reply"])
                inbox = json.loads(request(base, "/api/v1/alerts"))["items"]
                by_detail = {item["detail"]: item["id"] for item in inbox}
                warning = "Budget des tests IA : seuil de 50 % atteint (charges et réservations cumulées)."
                self.assertEqual(set(by_detail), {"Rappel de recette", warning})
                self.assertEqual(len(inbox), 2)
                read = "/api/v1/alerts/" + by_detail["Rappel de recette"] + "/read"
                with self.assertRaises(HTTPError) as forbidden:
                    request(base, read, "", key="invalid")
                self.assertEqual(forbidden.exception.code, 401)
                self.assertTrue(json.loads(request(base, read, ""))["read"])
                self.assertTrue(json.loads(request(base, read, ""))["read"])
                remaining = json.loads(request(base, "/api/v1/alerts"))["items"]
                self.assertEqual([item["id"] for item in remaining], [by_detail[warning]])
                request(base, "/api/v1/alerts/" + by_detail[warning] + "/read", "")
                self.assertEqual(json.loads(request(base, "/api/v1/alerts"))["items"], [])

            run(write)
            run(read)
