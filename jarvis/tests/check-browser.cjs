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

function audioFixture() {
  const rate = 16000, samples = rate * 2;
  const wav = Buffer.alloc(44 + samples * 2);
  wav.write("RIFF", 0); wav.writeUInt32LE(wav.length - 8, 4); wav.write("WAVEfmt ", 8);
  wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(rate, 24); wav.writeUInt32LE(rate * 2, 28);
  wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34);
  wav.write("data", 36); wav.writeUInt32LE(samples * 2, 40);
  for (let i = 0; i < samples; i++) wav.writeInt16LE(Math.round(6000 * Math.sin(i * 440 * 2 * Math.PI / rate)), 44 + i * 2);
  return wav.toString("base64");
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
      '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--remote-debugging-port=0', '--user-data-dir=' + join(dir, 'chrome'), 'about:blank'
    ], {stdio: ['ignore', 'ignore', 'pipe']});
    let chromeErrors = "";
    chrome.stderr.on("data", chunk => { chromeErrors = (chromeErrors + chunk).slice(-2000); });
    chrome.on('error', error => { console.error(error.message); });
    const portFile = await until(() => readFile(join(dir, "chrome", "DevToolsActivePort"), "utf8"), 45000)
      .catch(() => { throw new Error("Démarrage de Chrome impossible. " + chromeErrors); });
    const port = portFile.split("\n")[0];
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
    const sharedSession = (await response.json()).session_id;
    for (const [width, height] of [[390,844],[1024,768]]) {
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
      const layout = await run('(() => { const a = document.getElementById("app"); return [a.scrollWidth, innerWidth, getComputedStyle(a).display]; })()');
      assert.ok(layout[0] <= layout[1], JSON.stringify(layout));
      assert.equal(layout[2], width > 720 ? 'grid' : 'flex');
    }
    const frame = 'document.getElementById("reactor").toDataURL()';
    const moving = await run(frame);
    assert.ok(moving.length > 2000, "Le réacteur doit dessiner un canvas non vide");
    await until(async () => await run(frame) !== moving);
    await cdp("Emulation.setEmulatedMedia", {features:[{name:"prefers-reduced-motion", value:"reduce"}]});
    await until(() => run('matchMedia("(prefers-reduced-motion: reduce)").matches'));
    await delay(150);
    const still = await run(frame);
    await delay(150);
    assert.equal(await run(frame), still, "Le réacteur doit rester fixe en mouvement réduit");
    await run('Object.defineProperty(navigator,"onLine",{configurable:true,value:false}); dispatchEvent(new Event("offline")); true');
    assert.equal(await run('document.getElementById("state").textContent'), "HORS CONNEXION");
    assert.notEqual(await run(frame), still, "Le réacteur fixe doit encore refléter un changement d’état");
    await run('delete navigator.onLine; dispatchEvent(new Event("online")); true');
    await cdp("Emulation.setEmulatedMedia", {features:[]});

    await run(`(() => {
      const send = window.fetch.bind(window);
      const wav = Uint8Array.from(atob(${JSON.stringify(audioFixture())}), c => c.charCodeAt(0));
      window.fetch = (url, options) => new URL(url, location.href).pathname === "/api/v1/tts"
        ? Promise.resolve(new Response(wav, {headers:{"Content-Type":"audio/wav"}})) : send(url, options);
      document.getElementById("openSettings").click();
      document.getElementById("voiceTest").click();
      document.getElementById("closeSettings").click();
      return true;
    })()`);
    await until(() => run('document.getElementById("state").textContent === "RÉPONSE" && document.getElementById("caption").textContent.includes("Bonjour")'));
    await until(() => run('document.getElementById("state").textContent === "PRÊT" && !document.getElementById("caption").textContent'));
    await run('document.getElementById("openCommand").click(); document.getElementById("commandAlerts").click(); true');
    await until(() => run('document.getElementById("commandAlertItems").textContent.includes("Contrôle navigateur")'));
    await run('document.getElementById("commandMissions").click(); true');
    await until(() => run('document.getElementById("commandMissionItems").textContent.includes("Contrôle navigateur")'));
    // Horloge de recette fixe pour vérifier le comportement pendant la plage active.
    await run('window.Date = class extends Date { constructor(...args) { super(...(args.length ? args : ["2026-11-29T11:00:00Z"])); } }; document.getElementById("alertNotify").click(); true');
    await until(() => run('navigator.serviceWorker.getRegistration().then(r => r.getNotifications()).then(n => n.some(x => x.tag === "jarvis-urgent" && !x.body.includes("Contrôle navigateur")))'));
    await run('document.querySelector("#commandAlertItems button").click(); true');
    await until(() => run('document.getElementById("commandAlertsStatus").textContent === "Aucune alerte non lue."'));
    const sharedHeaders = {"Content-Type":"application/json","X-Jarvis-Key":"browser-fixture-local"};
    await run('document.getElementById("commandConnectors").open = true; true');
    await until(() => run('document.getElementById("connectorPolicyStatus").textContent === "Connecteur de missions actif."'));
    await run('document.getElementById("connectorPolicyToggle").click(); true');
    await until(() => run('document.getElementById("connectorPolicyStatus").textContent === "Connecteur de missions suspendu."'));
    const policy = await fetch(origin + "/api/v1/connectors/policy", {headers:sharedHeaders});
    assert.equal((await policy.json()).enabled, false);
    await run('document.getElementById("connectorPolicyToggle").click(); true');
    await until(() => run('document.getElementById("connectorPolicyStatus").textContent === "Connecteur de missions actif."'));

    await run(`(() => {
      localStorage.setItem("jarvis.session", ${JSON.stringify(sharedSession)});
      document.getElementById("commandHistory").closest("details").open = true;
      document.getElementById("commandSync").click();
      return true;
    })()`);
    await until(() => run('document.getElementById("commandHistory").textContent.includes("Contrôle navigateur")'));
    await run(`(() => {
      document.getElementById("commandDevices").closest("details").open = true;
      document.getElementById("commandEnrollLabel").value = "Agent de recette Chrome";
      document.getElementById("commandEnroll").requestSubmit();
      return true;
    })()`);
    await until(() => run('document.getElementById("commandEnrollToken").value.length === 76'));
    assert.equal(await run('Object.values(localStorage).some(value => value.includes(document.getElementById("commandEnrollToken").value))'), false);
    await run('document.getElementById("commandEraseToken").click(); true');
    assert.equal(await run('document.getElementById("commandEnrollToken").value'), "");
    await until(() => run('document.getElementById("commandDeviceItems").textContent.includes("Agent de recette Chrome")'));
    await run(`(() => {
      const row = document.querySelector("#commandDeviceItems li");
      const revoke = [...row.querySelectorAll("button")].find(button => button.textContent.includes("Révoquer"));
      window.confirm = () => false;
      revoke.click();
      if (revoke.disabled) throw new Error("Une annulation ne doit pas déclencher la révocation");
      window.confirm = () => true;
      revoke.click();
      return true;
    })()`);
    await until(() => run('document.getElementById("commandDeviceItems").textContent.includes("Inactif")'));
    const devices = await fetch(origin + "/api/v1/devices", {headers:sharedHeaders});
    assert.equal((await devices.json()).items[0].active, false);
    const addedElsewhere = await fetch(origin + "/api/v1/chat", {method:"POST", headers:sharedHeaders,
      body:JSON.stringify({message:"/rappel 0 Alerte ajoutée sur une autre session",session_id:sharedSession})});
    assert.equal(addedElsewhere.status, 200);
    await run('dispatchEvent(new Event("online")); true');
    await until(() => run('document.getElementById("commandAlertItems").textContent.includes("Alerte ajoutée sur une autre session")'));
    await until(() => run('document.getElementById("commandHistory").textContent.includes("Alerte ajoutée sur une autre session")'));

    const proposal = await fetch(origin + "/api/v1/chat", {method:"POST", headers:sharedHeaders,
      body:JSON.stringify({message:"/proposer-rappel 10 Demande reprise"})});
    assert.equal(proposal.status, 200);
    await run('document.getElementById("commandActions").click(); true');
    await until(() => run('!!document.querySelector("#commandActionItems button")'));
    await run('document.querySelector("#commandActionItems button").click(); true');
    await until(() => run('document.querySelector("#feed .action")?.textContent.includes("Demande reprise")'));
    await run('document.querySelector("#feed .action .row button:nth-child(2)").click(); true');
    await until(() => run('document.querySelector("#feed .action")?.textContent.includes("REFUSÉE")'));
    await run('document.getElementById("openCommand").click(); true');
    await run(`(() => {
      const send = window.fetch.bind(window);
      const id = "a".repeat(32);
      window.fetch = (url, options) => {
        const path = new URL(url, location.href).pathname;
        if (path === "/api/v1/actions") return Promise.resolve(Response.json([
          {id, operation:"todo.create", state:"uncertain"}
        ]));
        if (path === "/api/v1/actions/" + id + "/reconcile") {
          window.reconciliationFixture = JSON.parse(options.body);
          return Promise.resolve(Response.json({reconciled:true}));
        }
        return send(url, options);
      };
      document.getElementById("commandActions").click();
      return true;
    })()`);
    await until(() => run('document.getElementById("commandActionItems").textContent.includes("Résultat incertain")'));
    await run(`(() => {
      const form = document.querySelector("#commandActionItems form");
      form.querySelector("select").value = "no";
      form.querySelector("input").value = "Relevé de recette";
      form.requestSubmit();
      return true;
    })()`);
    await until(() => run('document.getElementById("commandActionStatus").textContent === "Résultat consigné."'));
    assert.deepEqual(await run("window.reconciliationFixture"), {happened:false,evidence:"Relevé de recette"});
    await run('document.getElementById("commandBriefing").click(); true');
    await until(() => run('document.getElementById("feed").textContent.includes("Aucun compte de briefing configuré.")'));
    await run('document.querySelector("#feed .speak").click(); true');
    await until(() => run('document.getElementById("state").textContent === "RÉPONSE" && document.getElementById("caption").textContent.includes("briefing")'));
    await until(() => run('document.getElementById("state").textContent === "PRÊT"'));
    await run(`(() => {
      const send = window.fetch.bind(window);
      let polls = 0;
      window.fetch = (url, options) => {
        const path = new URL(url, location.href).pathname;
        if (path === "/api/v1/chat") return Promise.resolve(Response.json({
          reply:"Rapport lancé", session_id:"signature-fixture", steps:1,
          reports:[{id:"signature-fixture",kind:"research"}]
        }));
        if (path === "/api/v1/reports/signature-fixture") return Promise.resolve(Response.json(
          ++polls === 1 ? {state:"running",done:1,total:2} : {state:"done",reply:"Rapport de recette"}
        ));
        return send(url, options);
      };
      const input = document.getElementById("input");
      input.value = "Lancer le rapport de recette";
      input.dispatchEvent(new Event("input"));
      document.getElementById("send").click();
      return true;
    })()`);
    await until(() => run('document.getElementById("state").textContent === "MISSION EN COURS" && document.querySelector(".prog i")?.style.width === "50%"'));
    await until(() => run('document.getElementById("state").textContent === "MISSION TERMINÉE"'));
    console.log('Chrome : portrait et paysage, réacteur animé et fixe, état hors connexion, lecture WAV et sous-titres, alertes, progression et succès d’une mission.');
  } finally {
    wire?.close(); chrome?.kill(); api?.kill();
    await delay(300);
    await rm(dir, {recursive:true, force:true}).catch(()=>{});
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
