// Aiguillage — pont page <-> extension.
// Ne relaie que les messages de la page elle-même, et seulement les actions connues.
(() => {
  const ALLOWED = new Set(['ping', 'status', 'list', 'get', 'delete']);
  const VERSION = chrome.runtime.getManifest().version;

  const announce = () =>
    window.postMessage({ source: 'aiguillage-ext', type: 'ready', version: VERSION }, location.origin);

  window.addEventListener('message', (ev) => {
    if (ev.source !== window || ev.origin !== location.origin) return;
    const m = ev.data;
    if (!m || m.source !== 'aiguillage-page') return;
    if (m.type === 'hello') { announce(); return; }
    if (!ALLOWED.has(m.action)) return;
    chrome.runtime.sendMessage({ action: m.action, payload: m.payload || {} }, (res) => {
      const err = chrome.runtime.lastError;
      window.postMessage({
        source: 'aiguillage-ext', type: 'response', id: m.id,
        ok: !err && res && res.ok,
        data: res && res.data,
        error: err ? err.message : (res && res.error)
      }, location.origin);
    });
  });

  announce();
  document.addEventListener('DOMContentLoaded', announce);
})();
