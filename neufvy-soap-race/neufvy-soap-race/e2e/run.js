'use strict';
// Essais de bout en bout dans un vrai navigateur (Chromium sans affichage, micro simulé).
//   npm run test:e2e
// Ce script démarre le serveur en mode sécurisé sur un port éphémère et pilote :
//   1. trois stations de chronométrage + l'écran spectateurs (chaîne départ -> intermédiaire -> arrivée -> podium) ;
//   2. trois postes radio (2 bénévoles, 1 PC COURSE) sur le canal audio collectif.
// PORTÉE : tout tourne sur UNE machine, en boucle locale, sans relais TURN (NSR_RADIO_LOCAL_TEST=1).
// Cela prouve la logique navigateur/serveur ; cela ne valide NI les téléphones réels (iOS/Android),
// NI les réseaux mobiles, NI un relais TURN. Playwright doit être disponible (non listé en dépendance).
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const auth=require('../auth');
const ROOT=path.join(__dirname,'..'),SHOTS=path.join(__dirname,'captures');
const PASSWORD='mot-de-passe-de-test-1';
const USERS={dir:'direction',sec:'securite',dora:'depart',ali:'arrivee',tom:'technique',vol1:'checkpoint',vol2:'checkpoint'};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const results=[];
async function step(name,fn){const t=Date.now();try{await fn();results.push({name,ok:true,ms:Date.now()-t});console.log('ok   - '+name)}catch(e){results.push({name,ok:false,error:e.message});console.log('FAIL - '+name+'\n       '+e.message.split('\n')[0]);throw e}}
function freePort(){return new Promise(r=>{const s=net.createServer();s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>r(p))})})}

(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'nsr-e2e-'));
 fs.mkdirSync(SHOTS,{recursive:true});
 fs.writeFileSync(path.join(dir,'users.json'),JSON.stringify({users:Object.entries(USERS).map(([username,role])=>({username,role,enabled:true,...auth.hash(PASSWORD)}))}));
 const port=await freePort(),base='http://127.0.0.1:'+port;
 const server=spawn(process.execPath,[path.join(ROOT,'server.js')],{env:{...process.env,PORT:String(port),NSR_USERS_FILE:path.join(dir,'users.json'),NSR_DATA_FILE:path.join(dir,'data','race.json'),NSR_RADIO_LOCAL_TEST:'1',NSR_TURN_URL:'',NSR_TURN_SECRET:''},stdio:['ignore','inherit','inherit']});
 const tokens={};
 async function call(user,method,url,body){const res=await fetch(base+url,{method,headers:{'content-type':'application/json',...(user?{'x-session-token':tokens[user]}:{})},body:body?JSON.stringify(body):undefined});const json=await res.json().catch(()=>null);if(!res.ok)throw Error(`${method} ${url} -> ${res.status} ${JSON.stringify(json)}`);return json}
 let browser;
 try{
  for(let i=0;i<50;i++){try{if((await fetch(base+'/api/auth/mode')).ok)break}catch{}await sleep(100)}
  for(const u of Object.keys(USERS))tokens[u]=(await call(null,'POST','/api/auth/login',{username:u,password:PASSWORD})).token;
  const checks={registration:true,documents:true,technical:true,briefing:true,physical:true,occupants:true,staff:true};
  let cp1,cp2;
  await step('préparation : secteurs, contrôles humains, piste ouverte et déclarée libre',async()=>{
   cp1=await call('sec','POST','/api/checkpoints/configure',{name:'Virage de la mairie',operator:'vol1'});
   cp2=await call('sec','POST','/api/checkpoints/configure',{name:'Chicane basse',operator:'vol2'});
   await call('sec','POST','/api/radio/post',{id:cp1.id,label:'Virage de la mairie',operator:'vol1',lat:49.468,lon:2.668});
   await call('sec','POST','/api/radio/post',{id:cp2.id,label:'Chicane basse',operator:'vol2',lat:49.466,lon:2.671});
   for(const [cp,op] of [[cp1,'vol1'],[cp2,'vol2']])await call('sec','POST','/api/checkpoints/status',{id:cp.id,state:'VERT',operator:op});
   await call('sec','POST','/api/action/posts/confirm',{covered:true});
   await call('dir','POST','/api/action/timing/verify',{sync:true,backup:true});
   await call('sec','POST','/api/action/track/open',{reason:'Reconnaissance à pied effectuée'});
   await call('dir','POST','/api/action/live/team',{number:'7',name:'Les Bolides',category:'Adultes',description:'Caisse en bois, freins à tambour',consent:false});
   await call('dir','POST','/api/action/live/team',{number:'12',name:'Savon Express',category:'Adolescents',consent:false});
   await call('dir','POST','/api/action/live/team',{number:'21',name:'Mini Fusée',category:'Enfants',consent:false});
  });
  browser=await chromium.launch({args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--disable-features=WebRtcHideLocalIpsWithMdns','--autoplay-policy=no-user-gesture-required']});
  const phone={viewport:{width:390,height:844},deviceScaleFactor:2,hasTouch:true,isMobile:true};
  const open=async(url,opts)=>{const ctx=await browser.newContext(opts);await ctx.grantPermissions(['microphone'],{origin:base}).catch(()=>{});const page=await ctx.newPage();page.on('pageerror',e=>console.log('   [erreur page '+url+'] '+e.message));await page.goto(base+url);return page};

  // ───────────── 1. Chronométrage : trois stations + LIVE ─────────────
  const stations={};
  await step('stations : connexion par identifiant et horloges fiables sur les trois postes',async()=>{
   for(const [user,station] of [['dora','DEPART'],['tom','INTERMEDIAIRE'],['ali','ARRIVEE']]){
    const p=await open('/station.html',phone);stations[station]=p;
    await p.fill('#user',user);await p.fill('#pass',PASSWORD);await p.selectOption('#station',station);await p.click('#login');
    await p.waitForSelector('#clock[data-state="FIABLE"]',{timeout:10000});
   }
   assert.equal(await stations.DEPART.isDisabled('#tap'),true,'sans départ autorisé, le bouton DÉPART est inactif');
  });
  const live=await open('/live.html',{viewport:{width:1280,height:720},deviceScaleFactor:2});
  async function race(number,name,splitMs,restMs,shots){
   await call('sec','POST','/api/action/track/clear',{});
   const a=await call('dora','POST','/api/action/run/authorize',{name,number,...checks});assert.equal(a.authorized,true,JSON.stringify(a));
   await call('dora','POST','/api/action/live/upcoming',{id:a.run.id});
   await stations.DEPART.waitForSelector('#tap:not([disabled])',{timeout:6000});
   if(shots){await live.waitForFunction(n=>document.getElementById('team').textContent===n,name,{timeout:5000});await live.screenshot({path:path.join(SHOTS,'live-1-presentation.png')});await stations.DEPART.screenshot({path:path.join(SHOTS,'station-depart-pret.png')})}
   const tStart=Date.now();await stations.DEPART.dispatchEvent('#tap','pointerdown');
   await stations.INTERMEDIAIRE.waitForSelector('#tap:not([disabled])',{timeout:6000});
   await live.waitForSelector('#race:not(.hidden)',{timeout:5000});
   assert.equal(await stations.DEPART.isDisabled('#tap'),true,'un second départ est impossible pendant la descente');
   await sleep(splitMs);
   const tSplit=Date.now();await stations.INTERMEDIAIRE.dispatchEvent('#tap','pointerdown');
   await live.waitForFunction(()=>/\d\d:\d\d\.\d\d/.test(document.getElementById('split').textContent),null,{timeout:5000});
   if(shots){await sleep(400);await live.screenshot({path:path.join(SHOTS,'live-2-en-piste.png')})}
   await sleep(restMs);
   const tEnd=Date.now();await stations.ARRIVEE.dispatchEvent('#tap','pointerdown');
   await live.waitForSelector('#finish:not(.hidden)',{timeout:5000});
   const r=await call('ali','GET','/api/manual/result?runId='+a.run.id);
   return {id:a.run.id,...r,pressedSplitMs:tSplit-tStart,pressedTotalMs:tEnd-tStart};
  }
  let first;
  await step('course 1 : départ, intermédiaire, arrivée ; temps cohérents avec les appuis',async()=>{
   first=await race('12','Savon Express',1500,1500,false);
   // Les temps publiés doivent correspondre au délai réel entre les appuis (tolérance : pilotage du navigateur).
   console.log(`       appuis : intermédiaire ${first.pressedSplitMs} ms, total ${first.pressedTotalMs} ms ; publié : ${first.intermediateMs} ms, ${first.totalMs} ms (±${first.uncertaintyMs} ms d'horloge)`);
   assert.ok(Math.abs(first.intermediateMs-first.pressedSplitMs)<150,'intermédiaire publié '+first.intermediateMs+' ms pour '+first.pressedSplitMs+' ms entre appuis');
   assert.ok(Math.abs(first.totalMs-first.pressedTotalMs)<150,'total publié '+first.totalMs+' ms pour '+first.pressedTotalMs+' ms entre appuis');
   assert.equal(first.official,false);
  });
  await step('course 2 : écart à l’intermédiaire et temps final sur l’écran spectateurs',async()=>{
   const second=await race('7','Les Bolides',600,600,true);
   const expectedRank=second.totalMs<first.totalMs?1:2; // l'ordre dépend des délais du navigateur
   assert.match(await live.textContent('#finishTime'),/^\d\d:\d\d\.\d\d$/);
   assert.match(await live.textContent('#finishRank'),new RegExp('Rang provisoire : '+expectedRank));
   assert.match(await live.textContent('#rankTitle'),/PROVISOIRE/);
   await live.screenshot({path:path.join(SHOTS,'live-3-arrivee.png')});
   await stations.ARRIVEE.screenshot({path:path.join(SHOTS,'station-arrivee.png')});
  });
  await step('STOP COURSE d’un bénévole : écran spectateurs suspendu, aucun chrono',async()=>{
   await call('vol1','POST','/api/checkpoints/status',{id:cp1.id,state:'ROUGE',reason:'Spectateur sur la piste'});
   await live.waitForSelector('#alert:not(.hidden)',{timeout:5000});
   assert.match(await live.textContent('#status'),/SUSPENDUE/);
   assert.equal(await live.textContent('#clock'),'—');
   await live.screenshot({path:path.join(SHOTS,'live-4-suspendue.png')});
   await call('sec','POST','/api/checkpoints/status',{id:cp1.id,state:'VERT',operator:'vol1'});
   assert.equal((await call(null,'GET','/api/public/live')).trackSuspended,true,'le retour au vert ne rouvre pas la piste');
   await call('sec','POST','/api/action/track/open',{reason:'Piste dégagée, vérifiée à pied'});
  });
  await step('course 3 puis validation de la direction : podium officiel',async()=>{
   await race('21','Mini Fusée',700,900,false);
   assert.equal(await live.isHidden('#podium'),true,'pas de podium avant validation humaine');
   await call('dir','POST','/api/action/ranking/approve',{});
   await live.waitForSelector('#podium:not(.hidden)',{timeout:5000});
   assert.equal(await live.locator('#podiumRows .step').count(),3);
   await sleep(2000);await live.screenshot({path:path.join(SHOTS,'live-5-podium.png'),fullPage:true});
  });
  await step('station sans réseau : horloge signalée non fiable, départ bloqué',async()=>{
   const p=stations.DEPART;
   await p.context().setOffline(true);
   await p.evaluate(()=>{lastSyncOk=Date.now()-130000;renderClock()}); // simule 130 s sans mesure
   assert.equal(await p.getAttribute('#clock','data-state'),'NON_FIABLE');
   assert.equal(await p.isDisabled('#tap'),true);
   await p.screenshot({path:path.join(SHOTS,'station-depart-hors-ligne.png')});
   await p.context().setOffline(false);
  });

  // ───────────── 2. Radio : canal collectif ─────────────
  const radio={};
  const linked=p=>p.evaluate(()=>[...mesh.values()].filter(i=>i.pc.connectionState==='connected').length);
  const heard=(p)=>p.evaluate(async()=>{const out=[];for(const item of mesh.values()){let bytes=0,level=0;for(const s of (await item.pc.getStats()).values())if(s.type==='inbound-rtp'&&s.kind==='audio'){bytes=s.bytesReceived||0;level=s.audioLevel||0}out.push({muted:item.audio?item.audio.muted:true,bytes,level})}return out});
  await step('radio : trois postes rejoignent le canal, liaisons établies sans micro',async()=>{
   for(const user of ['vol1','vol2','dora']){
    const p=await open('/radio.html',user==='dora'?{viewport:{width:1100,height:900},deviceScaleFactor:2}:phone);radio[user]=p;
    await p.fill('#user',user);await p.fill('#pass',PASSWORD);await p.click('#connect');
    await p.waitForSelector('#groupJoin:not([disabled])',{timeout:8000});await p.click('#groupJoin');
   }
   for(const user of ['vol1','vol2','dora'])await radio[user].waitForFunction(()=>mesh.size===2&&[...mesh.values()].every(i=>i.pc.connectionState==='connected'),null,{timeout:20000});
   for(const user of ['vol1','vol2','dora']){const h=await heard(radio[user]);assert.ok(h.every(x=>x.muted),'aucun flux écouté tant que personne n’a la parole')}
  });
  await step('radio : un bénévole parle, les deux autres l’entendent, lui seul',async()=>{
   const before={vol2:await heard(radio.vol2),dora:await heard(radio.dora)};
   const t0=Date.now();
   await radio.vol1.dispatchEvent('#groupTalk','pointerdown',{pointerId:1});
   await radio.vol1.waitForFunction(()=>groupTalking===true,null,{timeout:5000});
   for(const user of ['vol2','dora'])await radio[user].waitForFunction(()=>[...mesh.values()].filter(i=>i.audio&&!i.audio.muted).length===1,null,{timeout:5000});
   console.log('       délai appui -> écoute ouverte sur les deux postes : '+(Date.now()-t0)+' ms (boucle locale)');
   await sleep(1500);
   for(const user of ['vol2','dora']){
    const now=await heard(radio[user]);const open_=now.filter(x=>!x.muted);
    assert.equal(open_.length,1);
    const gained=open_[0].bytes-Math.max(...before[user].map(x=>x.bytes));
    assert.ok(gained>2000,user+' reçoit de l’audio ('+gained+' octets)');
   }
   assert.match(await radio.dora.textContent('#groupStatus'),/vol1 parle/,'le PC COURSE voit le nom du locuteur');
   assert.match(await radio.vol2.textContent('#groupStatus'),/Autre poste parle/,'un autre bénévole ne voit pas son identité');
   await radio.dora.waitForFunction(()=>document.querySelector('#map text')?.textContent.includes('À L’ANTENNE'),null,{timeout:8000});
   await radio.dora.screenshot({path:path.join(SHOTS,'radio-pc-benevole-a-l-antenne.png'),fullPage:true});
   await radio.vol1.screenshot({path:path.join(SHOTS,'radio-benevole-emission.png')});
  });
  await step('radio : un seul émetteur — la seconde prise de parole est refusée par le serveur',async()=>{
   await radio.vol2.dispatchEvent('#groupTalk','pointerdown',{pointerId:1});
   await radio.vol2.waitForFunction(()=>/occupé/.test(document.getElementById('groupStatus').textContent),null,{timeout:5000});
   assert.equal(await radio.vol2.evaluate(()=>groupTalking),false);
   await radio.vol2.dispatchEvent('#groupTalk','pointerup',{pointerId:1});
   assert.equal(await radio.vol1.evaluate(()=>groupTalking),true,'le locuteur garde la parole');
  });
  await step('radio : relâcher coupe le micro et libère le canal ; le PC COURSE prend la parole',async()=>{
   await radio.vol1.dispatchEvent('#groupTalk','pointerup',{pointerId:1});
   await radio.vol1.waitForFunction(()=>groupTalking===false&&groupStream===null,null,{timeout:5000});
   for(const user of ['vol2','dora'])await radio[user].waitForFunction(()=>[...mesh.values()].every(i=>!i.audio||i.audio.muted),null,{timeout:6000});
   await radio.dora.dispatchEvent('#groupTalk','pointerdown',{pointerId:1});
   await radio.dora.waitForFunction(()=>groupTalking===true,null,{timeout:5000});
   for(const user of ['vol1','vol2'])await radio[user].waitForFunction(()=>[...mesh.values()].filter(i=>i.audio&&!i.audio.muted).length===1,null,{timeout:5000});
   await radio.dora.dispatchEvent('#groupTalk','pointerup',{pointerId:1});
   await radio.dora.waitForFunction(()=>groupTalking===false,null,{timeout:5000});
  });
  await step('radio : un poste quitte puis rejoint ; les liaisons sont reconstruites',async()=>{
   await radio.vol2.click('#groupLeave');
   await radio.vol1.waitForFunction(()=>mesh.size===1,null,{timeout:8000});
   await radio.vol2.click('#groupJoin');
   for(const user of ['vol1','vol2','dora'])await radio[user].waitForFunction(()=>mesh.size===2&&[...mesh.values()].every(i=>i.pc.connectionState==='connected'),null,{timeout:20000});
  });
  await step('radio : liaison coupée de force — reconstruction automatique',async()=>{
   // vol2 est arrivé en dernier : il est l'initiateur de ses liaisons. On ferme côté dora (répondeur).
   await radio.dora.evaluate(()=>{const item=[...mesh.values()].find(i=>!i.initiator);iceFailures++;recover(item)});
   for(const user of ['vol2','dora'])await radio[user].waitForFunction(()=>mesh.size===2&&[...mesh.values()].every(i=>i.pc.connectionState==='connected'),null,{timeout:20000});
  });
  await step('radio : le PC COURSE voit la qualité des liaisons, pas les bénévoles',async()=>{
   await radio.dora.waitForFunction(()=>document.querySelectorAll('#quality li').length===3&&/bonne/.test(document.getElementById('quality').textContent),null,{timeout:15000});
   assert.equal(await radio.vol1.isHidden('#qualityPanel'),true);
   await radio.dora.screenshot({path:path.join(SHOTS,'radio-pc-qualite.png'),fullPage:true});
  });
  await step('radio : perte du serveur — micro coupé, canal déconnecté, reconnexion explicite demandée',async()=>{
   await radio.vol1.dispatchEvent('#groupTalk','pointerdown',{pointerId:1});
   await radio.vol1.waitForFunction(()=>groupTalking===true,null,{timeout:5000});
   await radio.vol1.context().setOffline(true);
   await radio.vol1.waitForFunction(()=>groupJoined===false&&groupTalking===false&&groupStream===null,null,{timeout:20000});
   assert.match(await radio.vol1.textContent('#groupStatus'),/déconnecté/i);
   await radio.vol1.screenshot({path:path.join(SHOTS,'radio-benevole-deconnecte.png')});
   // côté serveur, le bail de parole expire seul : le canal redevient libre sans intervention
   await radio.dora.waitForFunction(async()=>{const f=await api('floor');return f.busy===false},null,{timeout:20000,polling:1000});
  });
  // ───────────── 3. Écrans PC COURSE et bénévole ─────────────
  await step('PC COURSE (écran chronométrage) et écran bénévole',async()=>{
   const pc=await open('/pc-course.html?screen=timing',{viewport:{width:1280,height:800},deviceScaleFactor:2});
   await pc.fill('#user','dora');await pc.fill('#pass',PASSWORD);await pc.click('#login');
   await pc.waitForFunction(()=>/Trois stations manuelles/.test(document.getElementById('content').textContent),null,{timeout:8000});
   await pc.screenshot({path:path.join(SHOTS,'pc-course-chronometrage.png')});
   const b=await open('/benevole.html',phone);
   await b.fill('#user','vol2');await b.fill('#pass',PASSWORD);await b.click('#login');
   await b.waitForFunction(()=>document.getElementById('name').textContent==='Chicane basse',null,{timeout:8000});
   assert.equal((await b.textContent('body')).includes('Virage de la mairie'),false,'le bénévole ne voit que son secteur');
   await b.screenshot({path:path.join(SHOTS,'benevole-secteur.png')});
  });
  const v=await call('dir','GET','/api/audit/verify');assert.equal(v.ok,true);
  console.log(`\nJournal d'audit en ajout seul : ${v.entries} entrées, chaîne intacte.`);
 }finally{
  if(browser)await browser.close();
  server.kill();
  const pass=results.filter(r=>r.ok).length;
  console.log(`\n# e2e : ${pass} étape(s) réussie(s), ${results.length-pass} en échec`);
  if(pass!==results.length)process.exitCode=1;
 }
})().catch(e=>{console.error(e);process.exitCode=1});
