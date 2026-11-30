"""Serveur HTTP de recette locale, sans dépendance ni appel externe."""

import argparse
import hmac
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from .approvals import Approvals
from .budget import Budget, BudgetExceeded, configured_provider_limits
from .connectors import ConnectorPolicy, Connectors, Operation
from .conversations import Conversations
from .devices import Devices
from .embeddings import configured_embeddings
from .executive import Executive, configured_executive, draft_reply
from .facts import Facts
from .followups import FollowUps
from .memory import Memory
from .mission_commands import handle
from .missions import Missions
from .owner import Owner
from .provider_config import configured_routes
from .routing import ProviderUnavailable, collaborate, compare, complete
from .sessions import Sessions
from .web_push import configured_push

PREVIEW_OWNER = {"iss": "local-preview", "sub": "preview-owner"}
APP = Path(__file__).resolve().parents[1]
ASSETS = {
    "index.html": "text/html; charset=utf-8",
    "manifest.json": "application/manifest+json",
    "sw.js": "text/javascript; charset=utf-8",
    **{f"icon-{size}.png": "image/png" for size in (180, 192, 512)},
}


class Preview(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request():
            return False
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            hosts.update({"127.0.0.1", "localhost"})
        values = self.headers.get_all("Host") or []
        if len(values) != 1 or values[0].lower() not in hosts:
            self.send_json(403, {"detail": "Adresse de recette locale requise"})
            return False
        return True

    def send_data(self, status, content, media_type):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, data):
        self.send_data(status, json.dumps(data, ensure_ascii=False).encode(), "application/json")

    def owner_key_valid(self):
        supplied = self.headers.get("X-Jarvis-Key", "").encode("utf-8")
        return hmac.compare_digest(supplied, self.server.key)

    def bearer(self):
        scheme, _, token = self.headers.get("Authorization", "").partition(" ")
        return token if scheme.lower() == "bearer" else ""

    def authorized(self):
        if self.headers.get("Authorization"):
            token, now = self.bearer(), int(time.time())
            if self.server.owner_sessions.valid(token, now):
                return True
            if (self.command, self.path) in {
                ("GET", "/api/v1/connectors"), ("POST", "/api/v1/connectors/missions.list")
            } and self.server.owner_sessions.valid(token, now, scope="missions:read"):
                return True
        elif self.owner_key_valid():
            return True
        self.send_json(401, {"detail": "Accès de recette refusé"})
        return False

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"version": "recette-locale", "connectors": {}})
            return
        if self.path == "/api/v1/push/config":
            if self.authorized():
                self.send_json(200, {"public_key": self.server.push_public_key})
            return
        if self.path.startswith("/api/v1/diagnostics/"):
            if self.authorized():
                identity = self.path.removeprefix("/api/v1/diagnostics/")
                result = self.server.devices.diagnostic(PREVIEW_OWNER, identity, int(time.time()))
                self.send_json(200, result) if result is not None else self.send_json(404, {"detail": "Diagnostic introuvable"})
            return
        if self.path == "/api/v1/devices":
            if self.authorized():
                self.send_json(200, {"items": self.server.devices.statuses(PREVIEW_OWNER, int(time.time()))})
            return
        if self.path == "/api/v1/sessions":
            if self.authorized():
                self.send_json(200, {"items": self.server.conversations.recent()})
            return
        if self.path.startswith("/api/v1/sessions/"):
            if self.authorized():
                session = self.path.removeprefix("/api/v1/sessions/")
                self.send_json(200, {"items": self.server.conversations.history(session)})
            return
        if self.path == "/api/v1/missions":
            if self.authorized():
                self.server.missions.tick(int(time.time()))
                self.send_json(200, {"items": self.server.missions.list()})
            return
        if self.path == "/api/v1/budget":
            if self.authorized():
                self.send_json(200, self.server.budget.overview())
            return
        if self.path == "/api/v1/alerts":
            if self.authorized():
                now = int(time.time())
                self.server.budget.publish_alerts(now, self.server.missions.ingest_alert)
                self.server.missions.tick(now)
                self.send_json(200, {"items": self.server.missions.list(inbox=True)})
            return
        if self.path == "/api/v1/connectors":
            if self.authorized():
                self.send_json(200, {"operations": self.server.connectors.available({"missions:read"})})
            return
        if self.path == "/api/v1/connectors/policy":
            if self.authorized():
                enabled = "missions.list" in self.server.connectors.available({"missions:read"})
                self.send_json(200, {"operation": "missions.list", "enabled": enabled})
            return
        if self.path == "/api/v1/auth/connector-sessions":
            if self.authorized():
                self.send_json(200, {"items": self.server.owner_sessions.connector_sessions(int(time.time()))})
            return
        if self.path == "/api/v1/actions":
            if self.authorized():
                self.send_json(200, self.server.approvals.unresolved(PREVIEW_OWNER, int(time.time())))
            return
        if self.path.startswith("/api/v1/actions/"):
            if not self.authorized():
                return
            identity = self.path.removeprefix("/api/v1/actions/")
            action = self.server.approvals.get(PREVIEW_OWNER, identity)
            if action is None or action["state"] != "pending" or action["expires"] <= int(time.time()):
                self.send_json(404, {"detail": "Approbation en attente introuvable"})
                return
            payload = action["payload"]
            if action["operation"] == "missions.schedule":
                due = datetime.fromtimestamp(payload["due"], timezone.utc).astimezone(ZoneInfo("Europe/Paris"))
                summary = f"Planifier le {due:%d/%m/%Y à %H:%M} (Paris) : {payload['detail']}"
            elif action["operation"] == "todo.create":
                summary = f"Créer une tâche Microsoft To Do : {payload['title']} (liste {payload['list_id']})"
            else:
                self.send_json(404, {"detail": "Détails d’approbation indisponibles"})
                return
            expires_at = datetime.fromtimestamp(action["expires"], timezone.utc).isoformat()
            self.send_json(200, {"id": identity, "summary": summary, "expires_at": expires_at})
            return
        if self.path == "/jarvis":
            self.send_response(302)
            self.send_header("Location", "/jarvis/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        name = "index.html" if self.path == "/jarvis/" else self.path.removeprefix("/jarvis/")
        if self.path.startswith("/jarvis/") and name in ASSETS:
            self.send_data(200, (APP / name).read_bytes(), ASSETS[name])
            return
        self.send_json(404, {"detail": "Route inconnue"})

    def read_object(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 16_384:
            raise ValueError("Taille de requête invalide")
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError("Objet JSON requis")
        return data

    def do_POST(self):
        if self.path in {"/api/v1/auth/session", "/api/v1/auth/connector-session"}:
            if not self.owner_key_valid():
                self.send_json(401, {"detail": "Clé propriétaire requise"})
                return
            scope = "missions:read" if self.path.endswith("/connector-session") else "owner"
            token, expires = self.server.owner_sessions.issue(int(time.time()), scope=scope)
            response = {"token": token, "expires": expires}
            if scope != "owner":
                response["scope"] = scope
                response["reference"] = self.server.owner_sessions.connector_reference(token)
            self.send_json(201, response)
            return
        if self.path == "/api/v1/auth/session/revoke":
            if self.server.owner_sessions.revoke(self.bearer()):
                self.send_json(200, {"revoked": True})
            else:
                self.send_json(401, {"detail": "Session introuvable"})
            return
        if self.path in {"/api/v1/devices/claim-diagnostic", "/api/v1/devices/complete-diagnostic"}:
            credential = self.headers.get("X-Jarvis-Device", "")
            now = int(time.time())
            try:
                if self.path.endswith("/claim-diagnostic"):
                    job = self.server.devices.claim_diagnostic(credential, now)
                    self.send_json(200, {"job": job})
                else:
                    data = self.read_object()
                    if not isinstance(data.get("job_id"), str):
                        raise ValueError("Demande invalide")
                    self.server.devices.complete_diagnostic(credential, data["job_id"], data.get("status"), now)
                    self.send_json(200, {"ok": True})
            except PermissionError:
                self.send_json(403, {"detail": "Appareil ou demande non autorisés"})
            except ValueError:
                self.send_json(400, {"detail": "Diagnostic invalide"})
            return
        if self.path == "/api/v1/devices/report":
            try:
                credential = self.headers.get("X-Jarvis-Device", "")
                data = self.read_object()
                identity = self.server.devices.report(credential, int(time.time()), data)
            except PermissionError:
                self.send_json(403, {"detail": "Appareil non autorisé"})
            except ValueError:
                self.send_json(400, {"detail": "Diagnostic invalide"})
            else:
                self.send_json(200, {"device_id": identity})
            return
        if not self.authorized():
            return
        if self.path == "/api/v1/diagnostics":
            try:
                data = self.read_object()
                if not isinstance(data.get("device_id"), str):
                    raise ValueError("Appareil invalide")
                identity = self.server.devices.request_diagnostic(PREVIEW_OWNER, data["device_id"], int(time.time()))
            except PermissionError:
                self.send_json(403, {"detail": "Appareil indisponible"})
            except ValueError:
                self.send_json(400, {"detail": "Appareil invalide"})
            else:
                self.send_json(201, {"id": identity})
            return
        if self.path in {"/api/v1/push/subscribe", "/api/v1/push/unsubscribe"}:
            if self.server.push is None:
                self.send_json(503, {"detail": "Transport push non configuré"})
                return
            try:
                data = self.read_object()
                if self.path.endswith("/subscribe"):
                    self.server.push.subscribe(PREVIEW_OWNER, data)
                else:
                    self.server.push.unsubscribe(PREVIEW_OWNER, data.get("endpoint"))
            except (ValueError, PermissionError):
                self.send_json(400, {"detail": "Abonnement push refusé"})
            else:
                self.send_json(200, {"ok": True})
            return
        if self.path == "/api/v1/devices/revoke":
            try:
                identity = self.read_object().get("device_id")
                if not isinstance(identity, str) or len(identity) != 32 or any(
                    char not in "0123456789abcdef" for char in identity
                ):
                    raise ValueError()
            except ValueError:
                self.send_json(400, {"detail": "Identifiant d’appareil invalide"})
            else:
                changed = self.server.devices.revoke(PREVIEW_OWNER, identity)
                self.send_json(200, {"revoked": changed})
            return
        if self.path in {"/api/v1/devices/enroll", "/api/v1/devices/stop", "/api/v1/devices/resume"}:
            operation = self.path.rsplit("/", 1)[1]
            if operation == "enroll":
                try:
                    data = self.read_object()
                    credential = self.server.devices.enroll(PREVIEW_OWNER, data.get("label"), int(time.time()))
                except PermissionError:
                    self.send_json(409, {"detail": "Enrôlement suspendu"})
                except ValueError:
                    self.send_json(400, {"detail": "Nom d’appareil invalide"})
                else:
                    self.send_json(201, {"credential": credential})
            else:
                method = self.server.devices.stop if operation == "stop" else self.server.devices.resume
                method(PREVIEW_OWNER)
                self.send_json(200, {"stopped": operation == "stop"})
            return
        if self.path == "/api/v1/auth/connector-sessions/revoke":
            try:
                reference = self.read_object().get("reference")
                revoked = self.server.owner_sessions.revoke_connector(reference)
            except ValueError:
                self.send_json(400, {"detail": "Référence de session invalide"})
            else:
                self.send_json(200, {"revoked": revoked})
            return
        if self.path == "/api/v1/connectors/policy":
            try:
                data = self.read_object()
                if data.get("operation") != "missions.list" or type(data.get("enabled")) is not bool:
                    raise ValueError()
            except ValueError:
                self.send_json(400, {"detail": "Règle de connecteur invalide"})
            else:
                enabled = data["enabled"]
                self.server.connector_policy.set_enabled("missions.list", enabled)
                print(json.dumps({"actor": PREVIEW_OWNER["sub"], "operation": "missions.list",
                                  "event": "enabled" if enabled else "disabled"}), file=sys.stderr, flush=True)
                self.send_json(200, {"operation": "missions.list", "enabled": enabled})
            return
        if self.path == "/api/v1/connectors/missions.list":
            try:
                items = self.server.connectors.invoke("missions.list", {}, actor="preview",
                                                      permissions={"missions:read"})
            except PermissionError:
                self.send_json(403, {"detail": "Connecteur désactivé"})
            except OSError:
                self.send_json(503, {"detail": "Journal local indisponible"})
            else:
                self.send_json(200, {"items": items})
            return
        if self.path.startswith("/api/v1/alerts/"):
            key, separator, action = self.path.removeprefix("/api/v1/alerts/").partition("/")
            if separator and action == "read" and 1 <= len(key) <= 80 and all(
                char in "0123456789abcdefghijklmnopqrstuvwxyz-" for char in key
            ) and self.server.missions.mark_read(key, int(time.time())):
                self.send_json(200, {"read": True})
            else:
                self.send_json(404, {"detail": "Alerte introuvable"})
            return
        if self.path.startswith("/api/v1/actions/"):
            parts = self.path.split("/")
            if len(parts) != 6 or not parts[4].isalnum() or parts[5] not in {"confirm", "reject", "reconcile"}:
                self.send_json(404, {"detail": "Action inconnue"})
                return
            if parts[5] == "reconcile":
                try:
                    data = self.read_object()
                    changed = self.server.approvals.reconcile(
                        PREVIEW_OWNER, parts[4], happened=data.get("happened"), evidence=data.get("evidence")
                    )
                except ValueError:
                    self.send_json(400, {"detail": "Une vérification et sa référence sont requises"})
                else:
                    self.send_json(200 if changed else 409, {"reconciled": changed})
                return
            try:
                if parts[5] == "confirm":
                    result = self.server.approvals.approve(PREVIEW_OWNER, parts[4], int(time.time()),
                                                           permissions={"missions:write", "todo:write"})
                    self.send_json(200, result if isinstance(result, dict) else {"mission_id": result})
                elif self.server.approvals.reject(PREVIEW_OWNER, parts[4]):
                    self.send_json(200, {"rejected": True})
                else:
                    self.send_json(409, {"detail": "Action déjà traitée ou inconnue"})
            except (PermissionError, ValueError):
                self.send_json(409, {"detail": "Action inconnue, expirée ou déjà traitée"})
            except RuntimeError:
                self.send_json(502, {"detail": "Résultat incertain. Vérifier le connecteur avant rapprochement."})
            return
        if self.path == "/api/v1/claude/check":
            self.send_json(200, {"ok": False, "detail": "Fournisseur absent en recette locale"})
            return
        if self.path != "/api/v1/chat":
            self.send_json(501, {"detail": "Intégration indisponible en recette locale"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16_384:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get("message"), str):
                raise ValueError()
            message = data["message"].strip()
            if not message:
                raise ValueError()
        except ValueError:
            self.send_json(400, {"detail": "Message JSON invalide ou trop volumineux"})
            return

        command, _, argument = message.partition(" ")
        mission_id = None
        if command == "/mission":
            reference, _, operation = argument.strip().partition(" ")
            command, _, argument = operation.strip().partition(" ")
            if not 1 <= len(reference) <= 128 or command not in {"/ia", "/comparer", "/collaborer"}:
                self.send_json(400, {"detail": "Utiliser /mission RÉFÉRENCE /ia, /comparer ou /collaborer"})
                return
            if not self.server.missions.exists(reference):
                self.send_json(404, {"detail": "Mission introuvable"})
                return
            mission_id = reference

        model, pending = "RECETTE LOCALE", []
        if command == "/proposer-rappel":
            minutes, _, detail = argument.strip().partition(" ")
            if (not minutes.isascii() or not minutes.isdecimal() or len(minutes) > 5
                    or int(minutes) > 10080 or not 1 <= len(detail.strip()) <= 500):
                self.send_json(400, {"detail": "Utiliser /proposer-rappel MINUTES TEXTE"})
                return
            now = int(time.time())
            expires = now + 300
            action = self.server.approvals.propose(
                PREVIEW_OWNER, "missions.schedule", {"detail": detail.strip(), "due": now + int(minutes) * 60},
                expires, permissions={"missions:write"})
            pending.append({"id": action, "summary": f"Planifier dans {minutes} min : {detail.strip()}",
                            "expires_at": datetime.fromtimestamp(expires, timezone.utc).isoformat()})
            reply = "Rappel préparé. Valide l’action pour le planifier."
        elif command == "/proposer-tache":
            target = self.server.executive
            if "todo.create" not in self.server.connectors.available({"todo:write"}):
                self.send_json(503, {"detail": "Création Microsoft To Do non activée"})
                return
            title = argument.strip()
            if not 1 <= len(title) <= 255:
                self.send_json(400, {"detail": "Utiliser /proposer-tache TITRE (255 caractères maximum)"})
                return
            expires = int(time.time()) + 300
            action = self.server.approvals.propose(
                PREVIEW_OWNER, "todo.create", {"title": title, "list_id": target.task_list},
                expires, permissions={"todo:write"},
            )
            pending.append({"id": action, "summary": f"Créer une tâche Microsoft To Do : {title}",
                            "expires_at": datetime.fromtimestamp(expires, timezone.utc).isoformat()})
            reply = "Tâche préparée. Valide l’action pour l’ajouter à la liste Microsoft To Do configurée."
        elif command in {"/comparer", "/collaborer"}:
            left, right, prompt = (argument.strip().split(maxsplit=2) + ["", ""])[:3]
            if not prompt or left not in {"openai", "anthropic", "gemini"} or right not in {"openai", "anthropic", "gemini"} or left == right:
                self.send_json(400, {"detail": f"Utiliser {command} FOURNISSEUR1 FOURNISSEUR2 TEXTE avec deux fournisseurs distincts"})
                return
            try:
                if command == "/comparer":
                    results = compare(self.server.routes, self.server.budget, uuid4().hex, "personal",
                                      prompt, [left, right], is_test=True, mission_id=mission_id)
                    model = "COMPARAISON IA"
                    reply = "\n\n".join(f"{row['provider']} : {row.get('reply') or row.get('error')}" for row in results)
                else:
                    result = collaborate(self.server.routes, self.server.budget, uuid4().hex, "personal",
                                         prompt, [left, right], is_test=True, mission_id=mission_id)
                    model = result["model"]
                    review = "Réponse relue" if result["reviewed"] else "Relecture indisponible"
                    reply = f"{review}.\n\n{result['reply']}"
            except BudgetExceeded:
                self.send_json(429, {"detail": "Plafond des tests IA atteint"})
                return
            except (ProviderUnavailable, ValueError):
                self.send_json(503, {"detail": "Comparaison IA indisponible"})
                return
        elif command == "/ia":
            if not self.server.routes:
                self.send_json(503, {"detail": "Aucun fournisseur IA configuré en recette"})
                return
            provider, _, prompt = argument.strip().partition(" ")
            if provider not in {"auto", "openai", "anthropic", "gemini"} or not prompt.strip():
                self.send_json(400, {"detail": "Utiliser /ia FOURNISSEUR TEXTE"})
                return
            try:
                result = complete(self.server.routes, self.server.budget, uuid4().hex, "personal",
                                  prompt.strip(), provider=None if provider == "auto" else provider, is_test=True, mission_id=mission_id)
            except BudgetExceeded:
                self.send_json(429, {"detail": "Plafond des tests IA atteint"})
                return
            except (ProviderUnavailable, ValueError):
                self.send_json(502, {"detail": "Fournisseur IA indisponible"})
                return
            model = result["model"]
            reply = result["reply"]
        elif command == "/fils-outlook":
            try:
                reply = self.server.executive.outlook_threads(PREVIEW_OWNER)
            except (RuntimeError, ValueError):
                self.send_json(503, {"detail": "Lecture des fils Outlook indisponible"})
                return
        elif command == "/suivre-reponse":
            conversation, minutes, title = (argument.strip().split(maxsplit=2) + ["", ""])[:3]
            try:
                if not minutes.isascii() or not minutes.isdecimal() or len(minutes) > 5:
                    raise ValueError()
                self.server.followups.add(conversation, int(minutes), title, int(time.time()))
            except ValueError:
                self.send_json(400, {"detail": "Utiliser /suivre-reponse ID_OUTLOOK MINUTES OBJET"})
                return
            reply = "Suivi Outlook enregistré. Utilise /reponses pour le vérifier."
        elif command == "/reponses":
            reply = self.server.followups.inspect(self.server.executive.graph, PREVIEW_OWNER, int(time.time()),
                                                 alert=self.server.missions.ingest_alert)
        elif command == "/rappels-agenda":
            count, unavailable = self.server.executive.calendar_alerts(
                PREVIEW_OWNER, datetime.now(timezone.utc), alert=self.server.missions.ingest_alert)
            reply = f"{count} nouveau(x) rappel(s) de rendez-vous."
            if unavailable:
                reply += " Vérification partielle : " + ", ".join(unavailable) + "."
        elif command == "/briefing":
            reply = self.server.executive.briefing(PREVIEW_OWNER, datetime.now(timezone.utc))
        elif command == "/brouillon":
            try:
                reply = draft_reply(argument)
            except ValueError as error:
                self.send_json(400, {"detail": str(error)})
                return
        elif command == "/noter" and argument.strip():
            saved = self.server.memory.remember("personal", argument, "recette locale")
            reply = "Note enregistrée." if saved else "Cette note existe déjà."
        elif command == "/fait":
            label, _, value = argument.strip().partition(" ")
            try:
                identity, state = self.server.facts.declare("personal", label, value)
            except ValueError as error:
                self.send_json(400, {"detail": str(error)})
                return
            reply = ("Valeur en conflit : " if state == "pending" else "Fait enregistré : ") + str(identity)
        elif command == "/contradictions":
            rows = self.server.facts.conflicts("personal")
            reply = "\n".join(f"{row['id']} · {row['label']} : {row['current']} → {row['proposed']}"
                              for row in rows) or "Aucune contradiction à arbitrer."
        elif command in {"/adopter-fait", "/refuser-fait"}:
            reference = argument.strip()
            if not reference.isascii() or not reference.isdecimal() or len(reference) > 18:
                self.send_json(400, {"detail": "Identifiant du fait requis"})
                return
            changed = self.server.facts.resolve("personal", int(reference), accept=command == "/adopter-fait")
            reply = "Décision enregistrée." if changed else "Fait à arbitrer introuvable."
        elif command == "/chercher-sens":
            embed = self.server.embeddings
            if embed is None:
                self.send_json(503, {"detail": "Moteur de recherche sémantique local non configuré"})
                return
            try:
                result = self.server.memory.semantic_search("personal", argument, embed,
                                                           batch=embed.batch, candidate_limit=64)
            except ValueError as error:
                self.send_json(400, {"detail": str(error)})
                return
            except RuntimeError as error:
                self.send_json(503, {"detail": str(error)})
                return
            reply = "\n".join(f"{row['id']} · {row['body']}" for row in result["items"]) or "Aucune note proche."
            if result["truncated"]:
                reply += "\nRecherche limitée aux 64 notes personnelles les plus récentes."
        elif command == "/chercher":
            matches = self.server.memory.search("personal", argument, limit=5)
            reply = "\n".join(item["body"] for item in matches) or "Aucune note trouvée."
        elif command == "/notes":
            matches = self.server.memory.search("personal", argument, limit=10)
            reply = "\n".join(f"{item['id']} · {item['body']}" for item in matches) or "Aucune note trouvée."
        elif command == "/corriger-note":
            reference, _, text = argument.strip().partition(" ")
            if not reference.isascii() or not reference.isdecimal() or len(reference) > 18 or not text.strip():
                self.send_json(400, {"detail": "Utiliser /corriger-note ID TEXTE"})
                return
            try:
                updated = self.server.memory.revise("personal", int(reference), text, "correction locale")
            except ValueError as error:
                self.send_json(400, {"detail": str(error)})
                return
            reply = "Note corrigée." if updated else "Note introuvable."
        else:
            now = int(time.time())
            if command == "/alertes":
                self.server.budget.publish_alerts(now, self.server.missions.ingest_alert)
            reply = handle(self.server.missions, command, argument, now)
            if reply is None:
                reply = "Recette locale : /noter TEXTE, /chercher MOT, /rappel MINUTES TEXTE, /missions ou /alertes."
        session = self.server.conversations.record(data.get("session_id"), message, reply)
        self.send_json(200, {"reply": reply, "speech": reply, "steps": 1, "model": model,
                             "session_id": session, "pending_actions": pending})

    def do_DELETE(self):
        if not self.authorized():
            return
        if self.path.startswith("/api/v1/sessions/"):
            self.server.conversations.delete(self.path.removeprefix("/api/v1/sessions/"))
            self.send_json(200, {"deleted": True})
        else:
            self.send_json(404, {"detail": "Route inconnue"})


def make_server(port, key, database, *, routes=(), push=None, push_public_key=None, executive=None, embeddings=None, provider_limits=None):
    if not key:
        raise ValueError("Clé de recette requise")
    memory = Memory(database)
    missions = Missions(database)
    server = ThreadingHTTPServer(("127.0.0.1", port), Preview)
    server.key = key.encode("utf-8")
    server.routes = tuple(routes)
    server.embeddings = embeddings
    server.executive = executive if executive is not None else Executive()
    server.push = push
    server.push_public_key = push_public_key if push is not None else None
    server.budget = Budget(database, provider_limits=provider_limits)
    server.conversations = Conversations(database)
    server.followups = FollowUps(database)
    server.facts = Facts(database)
    server.owner_sessions = Sessions(database)
    server.memory = memory
    server.missions = missions
    operations = {
        "missions.list": Operation("missions:read", lambda _: missions.list()),
        "missions.schedule": Operation("missions:write", lambda data: missions.schedule(data["detail"], data["due"])),
    }
    target = server.executive
    if target.todo_write and target.graph and target.task_list:
        def create_todo(data):
            if data["list_id"] != target.task_list:
                raise RuntimeError("La liste approuvée ne correspond plus à la configuration")
            return {"task_id": target.graph.create_task(PREVIEW_OWNER, data["list_id"], data["title"])}

        operations["todo.create"] = Operation("todo:write", create_todo)
    server.connector_policy = ConnectorPolicy(database)
    server.connectors = Connectors(
        operations,
        lambda actor, name, event: print(json.dumps({"actor": actor, "operation": name, "event": event}),
                                          file=sys.stderr, flush=True),
        policy=server.connector_policy,
    )
    owner = Owner(PREVIEW_OWNER["iss"], PREVIEW_OWNER["sub"])
    server.approvals = Approvals(database, owner, server.connectors)
    server.devices = Devices(database, owner)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--database", type=Path, required=True)
    args = parser.parse_args()
    key = os.environ.get("JARVIS_PREVIEW_KEY")
    if not key:
        parser.error("Définir JARVIS_PREVIEW_KEY avant le démarrage")
    try:
        owner = Owner(PREVIEW_OWNER["iss"], PREVIEW_OWNER["sub"])
        routes = configured_routes(os.environ)
        provider_limits = configured_provider_limits(os.environ)
        executive = configured_executive(owner, os.environ)
        embeddings = configured_embeddings(os.environ)
        push, public_key = configured_push(args.database, owner, os.environ)
    except ImportError:
        parser.error("Le transport Web Push nécessite les dépendances optionnelles")
    except ValueError as error:
        parser.error(str(error))
    with make_server(args.port, key, args.database, routes=routes, push=push, push_public_key=public_key, executive=executive, embeddings=embeddings, provider_limits=provider_limits) as server:
        print(f"http://127.0.0.1:{server.server_port}/jarvis/", flush=True)
        server.service_actions = lambda: server.missions.tick(int(time.time()))
        shutdown = threading.Event()

        def send_pending():
            while not shutdown.wait(15):
                now = int(time.time())
                try:
                    server.budget.publish_alerts(now, server.missions.ingest_alert)
                    push.deliver(server.missions.list(inbox=True), now)
                except (ValueError, OSError):
                    print("Livraison Web Push indisponible", file=sys.stderr, flush=True)

        def check_executive():
            while not shutdown.wait(300):
                now = datetime.now(timezone.utc)
                try:
                    server.followups.inspect(executive.graph, PREVIEW_OWNER, int(now.timestamp()),
                                             alert=server.missions.ingest_alert)
                    executive.calendar_alerts(PREVIEW_OWNER, now, alert=server.missions.ingest_alert)
                except (OSError, ValueError):
                    print("Suivi exécutif temporairement indisponible", file=sys.stderr, flush=True)

        if os.environ.get("JARVIS_EXECUTIVE_BACKGROUND") == "1" and (executive.graph or executive.calendar):
            threading.Thread(target=check_executive, daemon=True).start()
        if push is not None:
            threading.Thread(target=send_pending, daemon=True).start()
        try:
            server.serve_forever(poll_interval=2)
        finally:
            shutdown.set()


if __name__ == "__main__":
    main()
