const {spawn} = require('node:child_process');
const {mkdtemp, readFile, rm} = require('node:fs/promises');
const {join, resolve} = require('node:path');
const {tmpdir} = require('node:os');
const assert = require('node:assert/strict');
const {setTimeout: delay} = require('node:timers/promises');

async function until(fn, timeout = 12000) {
  const end = Date.now() + timeout;
  do {
    try { const value = await fn(); if (value) return value; } catch {}
    await delay(100);
  } while (Date.now() < end);
  throw new Error('Condition de recette non satisfaite');
}

(async () => {
  const chromeBinary = process.env.JARVIS_CHROME || (
    process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'google-chrome'
  );
  const checkout = resolve(__dirname, '../..');
  const dir = await mkdtemp(join(tmpdir(), 'jarvis-browser-'));
  let chrome, api, wire;
  try {
    let address = '';
    api = spawn('python3', ['-m', 'jarvis.server.preview', '--port', '0', '--database', join(dir, 'preview.sqlite')],
      {cwd: checkout, env: {...process.env, JARVIS_PREVIEW_KEY: 'browser-fixture-local', JARVIS_PUSH_PUBLIC_KEY: '', JARVIS_ENABLE_PAID_TESTS: '', JARVIS_PROVIDER_MONTHLY_LIMITS: '{}', JARVIS_GRAPH_ACCESS_TOKEN: '', JARVIS_ICLOUD_USERNAME: '', JARVIS_ICLOUD_APP_PASSWORD: '', JARVIS_ICLOUD_CALDAV_URL: '', JARVIS_EXECUTIVE_BACKGROUND: '', JARVIS_LOCAL_EMBEDDING_MODEL: '', PYTHONDONTWRITEBYTECODE: '1'}});
    api.on('error', error => { address = String(error); });
    api.stdout.on('data', chunk => address += chunk);
    const pageUrl = await until(() => address.match(/http:\/\/127\.0\.0\.1:\d+\/jarvis\//)?.[0]);
    const origin = new URL(pageUrl).origin;
    chrome = spawn(chromeBinary, [
      '--headless=new', '--disable-gpu', '--no-first-run', '--disable-background-networking',
      '--remote-debugging-port=0', '--user-data-dir=' + join(dir, 'chrome'), 'about:blank'
    ], {stdio: 'ignore'});
    chrome.on('error', error => { console.error(error.message); });
    const port = (await until(() => readFile(join(dir, 'chrome', 'DevToolsActivePort'), 'utf8'))).split('\n')[0];
    const pages = await (await fetch('http://127.0.0.1:' + port + '/json')).json();
    wire = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      wire.addEventListener('open', resolve, {once:true});
      wire.addEventListener('error', reject, {once:true});
    });
    let next = 0;
    const pending = new Map();
    wire.onmessage = ({data}) => {
      const reply = JSON.parse(data);
      const hit = pending.get(reply.id);
      if (hit) { pending.delete(reply.id); reply.error ? hit.reject(reply.error) : hit.resolve(reply.result); }
    };
    const cdp = (method, params = {}) => new Promise((resolve, reject) => {
      const id = ++next; pending.set(id, {resolve, reject}); wire.send(JSON.stringify({id, method, params}));
    });
    const run = async (expression) => {
      const result = await cdp('Runtime.evaluate', {expression, returnByValue:true, awaitPromise:true});
      if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || 'Erreur navigateur');
      return result.result.value;
    };
    await cdp('Page.enable');
    await cdp('Network.enable');
    await cdp('Network.setBlockedURLs', {urls: ['*fonts.googleapis.com*', '*fonts.gstatic.com*']});
    await cdp('Browser.grantPermissions', {origin, permissions:['notifications']});
    await cdp('Page.addScriptToEvaluateOnNewDocument', {
      source: 'localStorage.setItem("jarvis.url",' + JSON.stringify(origin) + '); localStorage.setItem("jarvis.key","browser-fixture-local");'
    });
    await cdp('Page.navigate', {url: pageUrl});
    await until(() => run('!!document.getElementById("openCommand") && !!navigator.serviceWorker.controller'));
    const response = await fetch(origin + '/api/v1/chat', {method:'POST',
      headers:{'Content-Type':'application/json','X-Jarvis-Key':'browser-fixture-local'},
      body:JSON.stringify({message:'/rappel-urgent 0 Contrôle navigateur'})});
    assert.equal(response.status, 200);
    for (const [width, height] of [[390,844],[1024,768]]) {
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
      const layout = await run('(() => { const a = document.getElementById("app"); return [a.scrollWidth, innerWidth, getComputedStyle(a).display]; })()');
      assert.ok(layout[0] <= layout[1], JSON.stringify(layout));
      assert.equal(layout[2], width > 720 ? 'grid' : 'flex');
    }
    await run('document.getElementById("openCommand").click(); document.getElementById("commandAlerts").click(); true');
    await until(() => run('document.getElementById("commandAlertItems").textContent.includes("Contrôle navigateur")'));
    // Horloge de recette fixe pour vérifier le comportement pendant la plage active.
    await run('window.Date = class extends Date { constructor(...args) { super(...(args.length ? args : ["2026-11-29T11:00:00Z"])); } }; document.getElementById("alertNotify").click(); true');
    await until(() => run('navigator.serviceWorker.getRegistration().then(r => r.getNotifications()).then(n => n.some(x => x.tag === "jarvis-urgent" && !x.body.includes("Contrôle navigateur")))'));
    await run('document.querySelector("#commandAlertItems button").click(); true');
    await until(() => run('document.getElementById("commandAlertsStatus").textContent === "Aucune alerte non lue."'));
    console.log('Chrome : modes portrait et paysage, fil urgent, notification sans détail, accusé de lecture.');
  } finally {
    wire?.close(); chrome?.kill(); api?.kill();
    await delay(300);
    await rm(dir, {recursive:true, force:true}).catch(()=>{});
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
