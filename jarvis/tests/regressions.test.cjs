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
      keys: async () => ["jarvis-v15", "jarvis-v16", "another-app"],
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
  assert.deepEqual(deleted, ["jarvis-v15"]);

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
    setCaption() {}, setMode() {},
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
