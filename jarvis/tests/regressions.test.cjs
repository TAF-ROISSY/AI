const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");

function worker(fetch) {
  const handlers = new Map();
  const deleted = [];
  const fallback = {};
  const scope = "https://example.test/AI/jarvis/";
  vm.runInNewContext(readFileSync("jarvis/sw.js", "utf8"), {
    URL, fetch,
    self: {
      registration: { scope },
      clients: { claim() {} },
      addEventListener: (name, handler) => handlers.set(name, handler),
    },
    caches: {
      keys: async () => ["jarvis-v37", "jarvis-v38", "another-app"],
      delete: async (name) => deleted.push(name),
      open: async () => ({ match: async () => fallback }),
    },
  });
  return { handlers, deleted, fallback, scope };
}

test("le cache hors ligne se limite à l'interface publique de JARVIS", async () => {
  const { handlers, deleted, fallback, scope } = worker(async () => { throw new Error("offline"); });
  let activation;
  handlers.get("activate")({ waitUntil: (task) => { activation = task; } });
  await activation;
  assert.deepEqual(deleted, ["jarvis-v37"]);

  function dispatch(path, headers = []) {
    let response;
    handlers.get("fetch")({
      request: { method: "GET", url: new URL(path, scope).href, headers: new Map(headers) },
      respondWith: (result) => { response = result; },
    });
    return response;
  }
  assert.equal(await dispatch("./"), fallback);
  assert.equal(dispatch("./api/v1/actions"), undefined);
  assert.equal(dispatch("../index.html"), undefined);
  assert.equal(dispatch("./index.html", [["X-Jarvis-Key", "test"]]), undefined);
});

test("une réponse de synthèse arrivée après interruption ne déclenche aucune lecture", async () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const methods = source.slice(source.indexOf("  function stopVoice()"), source.indexOf("  const Rec ="));
  let finishFetch;
  let signal;
  let playCount = 0;
  const audio = {
    src: "",
    pause() {},
    removeAttribute() { this.src = ""; },
    play() { playCount++; },
  };
  const scope = {
    AbortController, audio, clearInterval,
    R: {}, meter: null, voiceTurn: 0, voiceRequest: undefined,
    window: {}, store: { get: () => "" },
    cfg: () => ({ url: "https://example.test", key: "test" }),
    setCaption() {}, setMode() {}, endVoiceMonitor() {},
    fetchRetry: (_, init) => {
      signal = init.signal;
      return new Promise((resolve) => { finishFetch = resolve; });
    },
  };
  vm.createContext(scope);
  vm.runInContext(methods, scope);
  const speaking = scope.speak("Bonjour");
  scope.stopVoice();
  assert.equal(signal.aborted, true);
  finishFetch({ ok: true, blob: async () => ({}) });
  await speaking;
  assert.equal(playCount, 0);
});

test("le mode conduite ignore la saisie et attend un ordre vocal", async () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const dialog = source.slice(source.indexOf("  const STOP_WORDS"), source.indexOf("  // ================= voix"));
  const requests = [];
  const speech = [];
  const scope = {
    convMode: "drive", voiceMode: () => true, busy: false, handsFree: false,
    send: {}, input: { value: "" }, store: { get() {}, set() {} },
    setMode() {}, add() {}, el() {}, esc: (text) => text, autosize() {}, botMessage() {},
    api: async (...args) => {
      requests.push(args);
      return { reply: "Bonjour", pending_actions: [{}] };
    },
    personalContext: () => assert.fail("contexte personnel transmis en mode conduite"),
    speak: (text) => speech.push(text),
  };
  vm.createContext(scope);
  vm.runInContext(dialog, scope);
  await scope.ask("Message écrit");
  assert.equal(requests.length, 0);
  await scope.ask("Question vocale", true);
  assert.equal(requests.length, 1);
  assert.equal(requests[0][1].body.mode, "voice");
  assert.equal(speech[0], "Une action attend votre validation à l’arrêt. Bonjour");
});

test("les états du réacteur suivent la connexion, la voix et les rapports", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function reactorState(");
  const end = source.indexOf("  function refreshReactor(", start);
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, end), scope);
  assert.equal(scope.reactorState("speak", false, 1, "done"), "offline");
  assert.equal(scope.reactorState("listen", true, 1, "alert"), "listen");
  assert.equal(scope.reactorState("idle", true, 1, null), "execute");
  for (const signal of ["done", "alert", "error"]) {
    assert.equal(scope.reactorState("idle", true, 0, signal), signal);
  }
  assert.equal(scope.reactorState("idle", true, 0, null), "idle");
});


test("la PWA autorise les orientations portrait et paysage", () => {
  const manifest = JSON.parse(readFileSync("jarvis/manifest.json", "utf8"));
  assert.equal(manifest.display, "standalone");
  assert.equal(manifest.orientation, undefined);
  assert.equal(manifest.scope, "./");
});

test("la vitesse et le volume vocaux restent dans la plage autorisée", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  let value = "2";
  const scope = vm.createContext({store: {get: () => value}});
  const start = source.indexOf("  function voiceSetting(");
  vm.runInContext(source.slice(start, source.indexOf("  function phoneVoice(", start)), scope);
  assert.equal(scope.voiceSetting("voiceRate", .75, 1.5), 1.5);
  value = "0";
  assert.equal(scope.voiceSetting("voiceRate", .75, 1.5), .75);
  assert.equal(scope.voiceSetting("voiceVolume", 0, 1), 0);
  value = "invalide";
  assert.equal(scope.voiceSetting("voiceVolume", 0, 1), 1);
});

test("le centre de commande affiche le budget en euros et refuse un solde invalide", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function formatBudget(");
  const scope = vm.createContext({Intl});
  vm.runInContext(source.slice(start, source.indexOf("  const commandCenter =", start)), scope);
  assert.match(scope.formatBudget({monthly_remaining_cents: 1234, test_remaining_cents: 0}), /12,34\s*€/);
  assert.throws(() => scope.formatBudget({monthly_remaining_cents: -1, test_remaining_cents: 0}));
});

test("les sous-titres suivent le temps de lecture ou le mot annoncé", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function captionIndex(");
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, source.indexOf("  function updateCaption(", start)), scope);
  assert.equal(scope.captionIndex(10, 2, 4, null), 5);
  assert.equal(scope.captionIndex(10, 4, 4, null), 9);
  assert.equal(scope.captionIndex(10, 100, 4, 2), 2);
});

test("la dictée est modifiable en mode écrit sans interrompre le mode conduite", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function submitDictation(");
  const calls = [];
  const scope = vm.createContext({
    input: {focus: () => calls.push("focus")}, store: {get: () => "1"}, convMode: "text",
    autosize() {}, setMode() {}, ask: (text, voice) => calls.push([text, voice])
  });
  vm.runInContext(source.slice(start, source.indexOf("  function toggleMic(", start)), scope);
  scope.submitDictation("À relire");
  assert.equal(scope.input.value, "À relire");
  assert.deepEqual(calls, ["focus"]);
  scope.convMode = "drive";
  scope.submitDictation("À envoyer");
  assert.deepEqual(calls[1], ["À envoyer", true]);
});

test("le détail budgétaire distingue les charges et les réservations", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function budgetBreakdown(");
  const scope = vm.createContext({Intl});
  vm.runInContext(source.slice(start, source.indexOf("  const commandCenter =", start)), scope);
  const rows = scope.budgetBreakdown([{provider: "IA", model: "m1", charged_cents: 12, pending_cents: 5},
                                      {charged_cents: -1, pending_cents: 1}]);
  assert.equal(rows.length, 1);
  assert.match(rows[0], /IA · m1 : 0,12\s*€ confirmé, 0,05\s*€ réservé/);
});

test("le tableau des appareils distingue les accès révoqués et les diagnostics absents", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function deviceLabels(");
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, source.indexOf("  const commandCenter =", start)), scope);
  const lines = scope.deviceLabels([
    {label: "Mac", active: true, system: "Darwin", architecture: "arm64"},
    {label: "Windows", active: false},
    {label: "Invalide"},
  ]);
  assert.deepEqual(Array.from(lines), ["Mac · Autorisé · Darwin arm64", "Windows · Inactif · Aucun diagnostic reçu"]);
});

test("les notifications navigateur respectent le mode conduite, la nuit et la déduplication", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function browserAlertIds(");
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, source.indexOf("  let checkingAlerts", start)), scope);
  const items = [{id: "new-1", priority: 1}, {id: "new-1", priority: 1}, {id: "old", priority: 1},
                 {id: "ordinary", priority: 2}, {id: "critical", priority: 0}];
  const seen = new Set(["old"]);
  assert.deepEqual(Array.from(scope.browserAlertIds(items, seen, 7, "text")), ["new-1"]);
  for (const [hour, mode] of [[23, "text"], [6, "voice"], [12, "drive"]]) {
    assert.equal(scope.browserAlertIds(items, seen, hour, mode).length, 0);
  }
});

test("la configuration refuse les destinations non chiffrées hors boucle locale", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function serverBase(");
  const scope = vm.createContext({URL});
  vm.runInContext(source.slice(start, source.indexOf("  const claudeKey =", start)), scope);
  assert.equal(scope.serverBase("https://example.test/prefix/"), "https://example.test/prefix");
  assert.equal(scope.serverBase("http://127.0.0.1:8765/"), "http://127.0.0.1:8765");
  for (const input of ["http://example.test", "http://localhost.example.test", "https://user@example.test",
                       "https://example.test#fragment", "https://example.test?query=1", "javascript:void(0)"]) {
    assert.equal(scope.serverBase(input), "");
  }
});

test("l’interruption vocale attend une voix soutenue après le démarrage de la lecture", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function interruptionDuration(");
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, source.indexOf("  function showListening(", start)), scope);
  let held = scope.interruptionDuration(0, .12, 85, 180);
  assert.equal(held, 0);
  held = scope.interruptionDuration(held, .07, 85, 330);
  assert.equal(held, 85);
  assert.equal(scope.interruptionDuration(held, .01, 85, 415), 0);
  assert.equal(scope.interruptionDuration(held, .08, 85, 415), 170);
});

test("le mode interruption conserve le début de la parole et coupe la synthèse", async () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  let recCtx = null");
  const end = source.indexOf("  async function stopServerRecording()", start);
  const proc = {connect() {}, disconnect() {}};
  const stream = {getTracks: () => [{stop() {}}]};
  let time = 0, stopped = 0;
  const scope = vm.createContext({
    recState: null, voiceTurn: 2, handsFree: true, R: {mode: "speak"},
    store: {get: () => "1"}, voiceMode: () => true, startCaptions() {},
    navigator: {mediaDevices: {getUserMedia: async () => stream}},
    window: {AudioContext: class {
      sampleRate = 48000;
      destination = {};
      async resume() {}
      createMediaStreamSource() { return {connect() {}, disconnect() {}}; }
      createScriptProcessor() { return proc; }
    }},
    performance: {now: () => time}, input: {}, mic: {classList: {add() {}}},
    setMode: (mode) => { scope.R.mode = mode; }, stopVoice: () => { stopped++; },
  });
  vm.runInContext(source.slice(start, end), scope);
  await scope.startServerRecording(true, 2);
  const frame = {inputBuffer: {getChannelData: () => new Float32Array(4096).fill(.09)}};
  time = 260;
  proc.onaudioprocess(frame);
  assert.equal(stopped, 0);
  time = 347;
  proc.onaudioprocess(frame);
  assert.equal(stopped, 1);
  assert.equal(scope.R.mode, "listen");
  assert.equal(scope.recState.chunks.length, 2);
  assert.equal(scope.recState.monitorTurn, null);
});


test("le service worker traite seulement le signal Web Push générique", async () => {
  const handlers = new Map(), calls = [];
  vm.runInNewContext(readFileSync("jarvis/sw.js", "utf8"), {
    URL, self: {
      registration: {scope: "https://example.test/jarvis/", showNotification: (...args) => calls.push(args)},
      addEventListener: (name, handler) => handlers.set(name, handler),
    }
  });
  const event = (value) => ({data: {text: () => value}, waitUntil() {}});
  handlers.get("push")(event("contenu inattendu"));
  assert.equal(calls.length, 0);
  handlers.get("push")(event("jarvis-urgent"));
  assert.equal(calls.length, 1);
  assert.equal(calls[0][1].tag, "jarvis-urgent");
  assert.equal(calls[0][1].silent, true);
});

test("l’annonce vocale exige le premier plan et un dialogue disponible", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function voiceAlertEligible(");
  const scope = vm.createContext({});
  vm.runInContext(source.slice(start, source.indexOf("  let checkingVoiceAlerts", start)), scope);
  assert.equal(scope.voiceAlertEligible(10, "voice", true, true), true);
  for (const settings of [[23,"voice",true,true], [12,"drive",true,true], [12,"voice",false,true], [12,"voice",true,false]]) {
    assert.equal(scope.voiceAlertEligible(...settings), false);
  }
});

test("le centre de commande montre les usages et les plafonds fournisseurs", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf("  function budgetScopeLines(");
  const scope = vm.createContext({Intl});
  vm.runInContext(source.slice(start, source.indexOf("  function deviceLabels(", start)), scope);
  const lines = scope.budgetScopeLines({
    by_purpose: [{realm: "work", purpose: "dialogue", charged_cents: 20, pending_cents: 10}],
    provider_limits: [{provider: "fixture", limit_cents: 100, remaining_cents: 60}],
    by_mission: [{mission_id: "fixture-ref", charged_cents: 45, pending_cents: 30}],
    missions_truncated: true,
    by_connector: [
      {connector: "openai.responses", charged_cents: 45, pending_cents: 30},
      {connector: null, charged_cents: 20, pending_cents: 0}
    ]
  });
  assert.match(lines[0], /Professionnel · Dialogue : 0,20\s*€ confirmé, 0,10\s*€ réservé/);
  assert.match(lines[2], /Mission fixture-ref : 0,45\s*€ confirmé, 0,30\s*€ réservé/);
  assert.match(lines[3], /25 missions/);
  assert.match(lines[4], /Connecteur OpenAI Responses : 0,45\s*€ confirmé, 0,30\s*€ réservé/);
  assert.match(lines[5], /Connecteur non renseigné/);
  assert.match(lines[1], /Plafond fixture : 0,60\s*€ disponibles sur 1,00\s*€/);
});

test("le clavier du réacteur ignore les répétitions sans faire défiler la page", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf('  cv.addEventListener("keydown"');
  let handler, activations = 0, prevented = 0;
  vm.runInNewContext(source.slice(start, source.indexOf("\n  });", start) + 6), {
    cv: {addEventListener: (_, listener) => { handler = listener; }},
    toggleMic: () => { activations++; },
  });
  const press = (key, repeat) => handler({key, repeat, preventDefault: () => { prevented++; }});
  press("Enter", false);
  press(" ", false);
  press(" ", true);
  press("Tab", false);
  assert.equal(activations, 2);
  assert.equal(prevented, 3);
});

test("le centre de commande déclenche le briefing et préserve une demande en cours", () => {
  const source = readFileSync("jarvis/index.html", "utf8");
  const start = source.indexOf('  $("commandBriefing").onclick');
  const end = source.indexOf('  $("commandConnections").onclick', start);
  const elements = {commandBriefing: {}, commandStatus: {}};
  const calls = [];
  const scope = vm.createContext({
    $: (id) => elements[id], busy: true,
    commandCenter: {close: () => calls.push("close")},
    ask: (message) => calls.push(message),
  });
  vm.runInContext(source.slice(start, end), scope);
  elements.commandBriefing.onclick();
  assert.equal(calls.length, 0);
  assert.match(elements.commandStatus.textContent, /réponse en cours/);
  scope.busy = false;
  elements.commandBriefing.onclick();
  assert.deepEqual(calls, ["close", "/briefing"]);
});
