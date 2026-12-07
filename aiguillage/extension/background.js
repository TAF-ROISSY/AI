// Aiguillage — service worker.
// Toutes les requêtes passent par un onglet du site concerné (claude.ai / chatgpt.com),
// exécutées dans la page elle-même : elles utilisent donc ta session déjà connectée,
// exactement comme si tu cliquais dans le site. Aucune donnée ne part ailleurs.

const SITES = {
  claude: 'https://claude.ai',
  chatgpt: 'https://chatgpt.com'
};

// Onglets ouverts par l'extension (fermés automatiquement après inactivité)
const ownTabs = {};          // provider -> tabId
const closeTimers = {};      // provider -> timeout

// ---------- Exécution d'un fetch dans un onglet du site ----------
async function getTab(provider) {
  const origin = SITES[provider];
  const tabs = await chrome.tabs.query({ url: origin + '/*' });
  let tab = tabs.find(t => t.status === 'complete') || tabs[0];
  if (!tab) {
    tab = await chrome.tabs.create({ url: origin + '/', active: false, pinned: true });
    ownTabs[provider] = tab.id;
  }
  if (tab.status !== 'complete') await waitComplete(tab.id);
  if (ownTabs[provider] === tab.id) {
    clearTimeout(closeTimers[provider]);
    closeTimers[provider] = setTimeout(() => {
      chrome.tabs.remove(tab.id).catch(() => {});
      delete ownTabs[provider];
    }, 90000);
  }
  return tab.id;
}

function waitComplete(tabId) {
  return new Promise((resolve, reject) => {
    const to = setTimeout(() => { chrome.tabs.onUpdated.removeListener(l); reject(new Error('Le site met trop de temps à charger')); }, 30000);
    const l = (id, info) => {
      if (id === tabId && info.status === 'complete') {
        clearTimeout(to); chrome.tabs.onUpdated.removeListener(l); setTimeout(resolve, 600);
      }
    };
    chrome.tabs.onUpdated.addListener(l);
  });
}

// Fonction injectée dans la page (aucune référence extérieure)
async function pageFetch(path, method, headers, body) {
  try {
    const r = await fetch(path, {
      method: method || 'GET',
      credentials: 'include',
      headers: Object.assign({ 'Accept': 'application/json' }, headers || {}),
      body: body ? JSON.stringify(body) : undefined
    });
    const text = await r.text();
    return { status: r.status, text };
  } catch (e) {
    return { status: 0, text: String(e && e.message || e) };
  }
}

async function call(provider, path, { method = 'GET', headers, body } = {}) {
  const tabId = await getTab(provider);
  const [res] = await chrome.scripting.executeScript({
    target: { tabId }, world: 'MAIN', func: pageFetch,
    args: [path, method, headers || null, body || null]
  });
  const r = res && res.result;
  if (!r) throw new Error('Pas de réponse du site ' + provider);
  if (r.status === 401 || r.status === 403) throw new Error(`Non connecté à ${provider === 'claude' ? 'Claude' : 'ChatGPT'} (connecte-toi dans Chrome puis réessaie)`);
  if (r.status < 200 || r.status >= 300) throw new Error(`${provider} a répondu ${r.status} : ${r.text.slice(0, 160)}`);
  if (!r.text) return null;
  try { return JSON.parse(r.text); } catch { return r.text; }
}

// ---------- Claude ----------
let claudeOrg = null;
async function claudeOrgId() {
  if (claudeOrg) return claudeOrg;
  const orgs = await call('claude', '/api/organizations');
  if (!Array.isArray(orgs) || !orgs.length) throw new Error('Aucune organisation Claude trouvée');
  const chat = orgs.find(o => (o.capabilities || []).includes('chat')) || orgs[0];
  claudeOrg = chat.uuid;
  return claudeOrg;
}

async function claudeList() {
  const org = await claudeOrgId();
  const out = new Map();
  const limit = 100;
  for (let offset = 0; offset < 5000; offset += limit) {
    const page = await call('claude', `/api/organizations/${org}/chat_conversations?limit=${limit}&offset=${offset}`);
    const arr = Array.isArray(page) ? page : (page && page.data) || [];
    let added = 0;
    for (const c of arr) {
      if (out.has(c.uuid)) continue;
      added++;
      out.set(c.uuid, {
        id: c.uuid, provider: 'claude',
        title: c.name || '(sans titre)',
        created: c.created_at, updated: c.updated_at,
        project: (c.project && c.project.name) || '',
        url: `https://claude.ai/chat/${c.uuid}`
      });
    }
    if (arr.length < limit || !added) break;
  }
  return [...out.values()];
}

function claudeText(m) {
  if (m.text) return m.text;
  return (m.content || []).map(b => b.type === 'text' ? b.text : (b.type === 'tool_use' ? `[outil : ${b.name}]` : '')).filter(Boolean).join('\n');
}

async function claudeGet(id) {
  const org = await claudeOrgId();
  const c = await call('claude', `/api/organizations/${org}/chat_conversations/${id}?tree=True&rendering_mode=messages&render_all_tools=true`);
  const msgs = (c.chat_messages || []).map(m => ({ role: m.sender === 'human' ? 'user' : 'assistant', text: claudeText(m) }));
  return { title: c.name, messages: msgs };
}

async function claudeDelete(id) {
  const org = await claudeOrgId();
  await call('claude', `/api/organizations/${org}/chat_conversations/${id}`, { method: 'DELETE' });
  return true;
}

// ---------- ChatGPT ----------
let gptToken = null, gptTokenAt = 0;
async function gptAuth() {
  if (gptToken && Date.now() - gptTokenAt < 10 * 60 * 1000) return { Authorization: 'Bearer ' + gptToken };
  const s = await call('chatgpt', '/api/auth/session');
  if (!s || !s.accessToken) throw new Error('Non connecté à ChatGPT (connecte-toi dans Chrome puis réessaie)');
  gptToken = s.accessToken; gptTokenAt = Date.now();
  return { Authorization: 'Bearer ' + gptToken };
}

const tsToIso = t => t ? (typeof t === 'number' ? new Date(t * 1000).toISOString() : t) : null;

async function gptList() {
  const headers = await gptAuth();
  const out = new Map();
  const limit = 100;
  for (let offset = 0; offset < 5000; offset += limit) {
    const page = await call('chatgpt', `/backend-api/conversations?offset=${offset}&limit=${limit}&order=updated`, { headers });
    const arr = (page && page.items) || [];
    for (const c of arr) {
      out.set(c.id, {
        id: c.id, provider: 'chatgpt',
        title: c.title || '(sans titre)',
        created: tsToIso(c.create_time), updated: tsToIso(c.update_time),
        project: '',
        url: `https://chatgpt.com/c/${c.id}`
      });
    }
    if (arr.length < limit) break;
  }
  return [...out.values()];
}

async function gptGet(id) {
  const headers = await gptAuth();
  const c = await call('chatgpt', `/backend-api/conversation/${id}`, { headers });
  const map = c.mapping || {};
  const chain = [];
  let node = c.current_node;
  while (node && map[node]) { chain.push(map[node]); node = map[node].parent; }
  chain.reverse();
  const msgs = [];
  for (const n of chain) {
    const m = n.message;
    if (!m || !m.content) continue;
    const role = m.author && m.author.role;
    if (role !== 'user' && role !== 'assistant') continue;
    const parts = (m.content.parts || []).map(p => typeof p === 'string' ? p : (p && p.text) || '').filter(Boolean);
    if (parts.length) msgs.push({ role, text: parts.join('\n') });
  }
  return { title: c.title, messages: msgs };
}

async function gptDelete(id) {
  const headers = await gptAuth();
  await call('chatgpt', `/backend-api/conversation/${id}`, {
    method: 'PATCH', headers: Object.assign({ 'Content-Type': 'application/json' }, headers), body: { is_visible: false }
  });
  return true;
}

// ---------- Routage ----------
const HANDLERS = {
  ping: async () => ({ version: chrome.runtime.getManifest().version }),
  status: async ({ provider }) => {
    try {
      if (provider === 'claude') await claudeOrgId(); else await gptAuth();
      return { connected: true };
    } catch (e) { return { connected: false, error: e.message }; }
  },
  list: async ({ provider }) => provider === 'claude' ? claudeList() : gptList(),
  get: async ({ provider, id }) => provider === 'claude' ? claudeGet(id) : gptGet(id),
  delete: async ({ provider, id }) => provider === 'claude' ? claudeDelete(id) : gptDelete(id)
};

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  const h = HANDLERS[msg && msg.action];
  if (!h) return false;
  const p = msg.payload || {};
  if (msg.action !== 'ping' && !SITES[p.provider]) { sendResponse({ ok: false, error: 'Fournisseur inconnu' }); return false; }
  h(p).then(data => sendResponse({ ok: true, data }))
      .catch(e => sendResponse({ ok: false, error: e.message || String(e) }));
  return true;
});
