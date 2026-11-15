'use strict';
// V45 : test d'intégration. Le serveur réel est démarré en mode sécurisé (comptes, sessions) sur un port
// éphémère et un dossier de données temporaire. Les versions précédentes ne chargeaient jamais server.js.
const test=require('node:test'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net');
const auth=require('../auth');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'nsr-http-'));
const PASSWORD='mot-de-passe-de-test-1';
const USERS={dir:'direction',sec:'securite',dora:'depart',ali:'arrivee',tom:'technique',vol1:'checkpoint',vol2:'checkpoint',org:'organisation'};
fs.writeFileSync(path.join(dir,'users.json'),JSON.stringify({users:Object.entries(USERS).map(([username,role])=>({username,role,enabled:true,...auth.hash(PASSWORD)}))}));
let base,child;const tokens={};
function freePort(){return new Promise(r=>{const s=net.createServer();s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>r(p))})})}
async function call(user,method,url,body,headers={}){
 const res=await fetch(base+url,{method,headers:{'content-type':'application/json',...(user?{'x-session-token':tokens[user]}:{}),...headers},body:body?JSON.stringify(body):undefined});
 const text=await res.text();let json=null;try{json=JSON.parse(text)}catch{}
 return {status:res.status,json,text};
}
const ok=async(...a)=>{const r=await call(...a);assert.ok(r.status<300,`${a[1]} ${a[2]} -> ${r.status} ${r.text}`);return r.json};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
test.before(async()=>{
 const port=await freePort();base='http://127.0.0.1:'+port;
 child=spawn(process.execPath,[path.join(__dirname,'..','server.js')],{env:{...process.env,PORT:String(port),NSR_USERS_FILE:path.join(dir,'users.json'),NSR_DATA_FILE:path.join(dir,'data','race.json'),NSR_RADIO_LOCAL_TEST:'1',NSR_TURN_URL:'',NSR_TURN_SECRET:''},stdio:['ignore','pipe','pipe']});
 let err='';child.stderr.on('data',d=>err+=d);
 for(let i=0;i<50;i++){try{const r=await fetch(base+'/api/auth/mode');if(r.ok)break}catch{}if(child.exitCode!==null)throw Error('Le serveur ne démarre pas : '+err);await sleep(100)}
 for(const u of Object.keys(USERS)){const r=await call(null,'POST','/api/auth/login',{username:u,password:PASSWORD});assert.equal(r.status,200,r.text);tokens[u]=r.json.token}
});
test.after(()=>child?.kill());

test('HTTP: server starts in secured mode and serves the public pages',async()=>{
 assert.deepEqual((await call(null,'GET','/api/auth/mode')).json,{secured:true});
 for(const p of ['/','/live.html','/live.js','/live-reliability.js','/station.html','/station.js','/radio.html','/radio-mesh.js','/session.js','/pc-course.html','/benevole.html'])assert.equal((await call(null,'GET',p)).status,200,p);
 assert.equal((await call(null,'GET','/server.js')).status,404);
 assert.equal((await call(null,'GET','/api/state')).status,401);
 assert.equal((await call(null,'POST','/api/auth/login',{username:'dir',password:'faux'})).status,400);
});
test('HTTP: sensor timing endpoint is retired',async()=>{assert.equal((await call(null,'POST','/api/timing/hardware',{})).status,410)});

let cp1,cp2,runId;
test('HTTP: sectors configured; volunteer is confined to own sector',async()=>{
 cp1=await ok('sec','POST','/api/checkpoints/configure',{name:'Virage de la mairie',operator:'vol1'});
 cp2=await ok('sec','POST','/api/checkpoints/configure',{name:'Chicane basse',operator:'vol2'});
 await ok('sec','POST','/api/radio/post',{id:cp1.id,label:'Virage de la mairie',operator:'vol1'});
 await ok('sec','POST','/api/radio/post',{id:cp2.id,label:'Chicane basse',operator:'vol2'});
 const c=await ok('vol1','GET','/api/course/console');
 assert.equal(c.scope,'OWN_SECTOR');assert.equal(c.points.length,1);assert.equal(c.points[0].id,cp1.id);assert.equal(c.track,undefined);assert.equal(JSON.stringify(c).includes('Chicane'),false);
 for(const [m,u,b] of [['GET','/api/state'],['GET','/api/phase2'],['GET','/api/export'],['GET','/api/manual/status'],['GET','/api/audit/verify'],['POST','/api/action/event/add',{description:'x'}],['POST','/api/record',{module:'M01',title:'x'}],['POST','/api/work-item',{module:'M01',title:'abc'}]])
  assert.equal((await call('vol1',m,u,b)).status,403,m+' '+u);
 assert.notEqual((await call('vol1','POST','/api/checkpoints/status',{id:cp2.id,state:'ROUGE',reason:'test'})).status,200);
 // un rouge initial ne peut pas être levé par le bénévole
 assert.notEqual((await call('vol1','POST','/api/checkpoints/status',{id:cp1.id,state:'VERT'})).status,200);
 await ok('sec','POST','/api/checkpoints/status',{id:cp1.id,state:'VERT',operator:'vol1'});
 await ok('sec','POST','/api/checkpoints/status',{id:cp2.id,state:'VERT',operator:'vol2'});
});
test('HTTP: /api/state hides personal data and audit from operational roles',async()=>{
 await ok('org','POST','/api/registration/create',{teamName:'Les Bolides',contactName:'Parent Test',email:'parent@example.org',category:'Enfants',team:'Les Bolides',contact:'Parent Test'}).catch(()=>null);
 const full=await ok('dir','GET','/api/state');const limited=await ok('dora','GET','/api/state');
 assert.ok(full.db.audit.length>0);assert.equal(limited.db.audit.length,0);assert.equal(limited.db.registrations.length,0);assert.equal(limited.db.publicIntake,undefined);
 assert.equal(JSON.stringify(limited).includes('parent@example.org'),false);
});
test('HTTP: start is impossible until every human control is done',async()=>{
 const checks={name:'Bolide',number:'7',registration:true,documents:true,technical:true,briefing:true,physical:true,occupants:true,staff:true};
 assert.equal((await ok('dora','POST','/api/action/run/authorize',checks)).authorized,false);
 await ok('sec','POST','/api/action/posts/confirm',{covered:true});
 await ok('dir','POST','/api/action/timing/verify',{sync:true,backup:true});
 await ok('sec','POST','/api/action/track/open',{reason:'Reconnaissance à pied effectuée'});
 assert.equal((await ok('dora','POST','/api/action/run/authorize',checks)).authorized,false); // piste non déclarée libre
 await ok('sec','POST','/api/action/track/clear',{});
 const a=await ok('dora','POST','/api/action/run/authorize',checks);assert.equal(a.authorized,true);runId=a.run.id;
 assert.equal((await ok('dora','POST','/api/action/run/authorize',{...checks,number:'8'})).authorized,false); // une seule autorisation
});
async function sync(user,station,device){
 const samples=[];for(let i=0;i<3;i++){const a=Date.now(),t=await ok(null,'GET','/api/manual-time'),b=Date.now();samples.push({clientSend:a,clientReceive:b,serverTime:t.serverTime,proof:t.proof,rtt:b-a})}
 samples.sort((x,y)=>x.rtt-y.rtt);
 return ok(user,'POST','/api/manual/clock',{station,...samples[0]},{'x-station-device':device});
}
test('HTTP: three manual stations time a full run, visible on the public live state',async()=>{
 // sans synchronisation des trois postes : départ refusé, autorisation intacte
 const early=await call('dora','POST','/api/manual/event',{station:'DEPART',runId,clientAt:Date.now(),eventId:'evt-depart-0001'},{'x-station-device':'tab-depart'});
 assert.equal(early.status,400);
 assert.equal((await sync('dora','DEPART','tab-depart')).confidence,'FIABLE');
 await sync('tom','INTERMEDIAIRE','tel-milieu');await sync('ali','ARRIVEE','tab-arrivee');
 assert.equal((await ok('ali','GET','/api/manual/status')).chain.state,'FIABLE');
 assert.equal((await call('ali','POST','/api/manual/event',{station:'DEPART',runId,clientAt:Date.now()},{'x-station-device':'tab-arrivee'})).status,403); // mauvais poste
 const forged=await call('dora','POST','/api/manual/clock',{station:'DEPART',clientSend:Date.now()-10,clientReceive:Date.now(),serverTime:Date.now()+5000,proof:'a'.repeat(64)},{'x-station-device':'tab-depart'});
 assert.equal(forged.status,400);
 const runs=await ok('dora','GET','/api/manual/runs?station=DEPART');assert.equal(runs.active[0].id,runId);
 const body={station:'DEPART',runId,clientAt:Date.now(),eventId:'evt-depart-0001'};
 const start=await call('dora','POST','/api/manual/event',body,{'x-station-device':'tab-depart'});assert.equal(start.status,201,start.text);
 const replay=await call('dora','POST','/api/manual/event',{...body,clientAt:Date.now()},{'x-station-device':'tab-depart'});assert.equal(replay.status,200);assert.equal(replay.json.id,start.json.id);
 let pub=await ok(null,'GET','/api/public/live');assert.equal(pub.live.status,'EN_PISTE');assert.equal(pub.trackSuspended,false);assert.equal(pub.timingConfidence,'FIABLE');
 // une seule caisse : aucun autre passage ne peut être autorisé pendant la descente
 assert.equal((await ok('dora','POST','/api/action/run/authorize',{name:'Autre',number:'9',registration:true,documents:true,technical:true,briefing:true,physical:true,occupants:true,staff:true})).authorized,false);
 await sleep(120);
 await ok('tom','POST','/api/manual/event',{station:'INTERMEDIAIRE',runId,clientAt:Date.now(),eventId:'evt-milieu-0001'},{'x-station-device':'tel-milieu'});
 pub=await ok(null,'GET','/api/public/live');assert.ok(pub.live.intermediateMs>=100&&pub.live.intermediateMs<5000);
 await sleep(120);
 await ok('ali','POST','/api/manual/event',{station:'ARRIVEE',runId,clientAt:Date.now(),eventId:'evt-arrivee-001'},{'x-station-device':'tab-arrivee'});
 const result=await ok('ali','GET','/api/manual/result?runId='+runId);
 assert.ok(result.totalMs>=220&&result.totalMs<10000);assert.ok(result.intermediateMs<result.totalMs);assert.equal(result.official,false);assert.equal(result.certified,false);
 pub=await ok(null,'GET','/api/public/live');
 assert.equal(pub.lastFinish.elapsedMs,result.totalMs);assert.equal(pub.standings[0].scoreMs,result.totalMs);assert.equal(pub.official,false);assert.deepEqual(pub.podium,[]);
 const text=JSON.stringify(pub);for(const s of ['dora','tab-depart','audit','vol1'])assert.equal(text.includes(s),false,s);
});
test('HTTP: volunteer STOP closes the track; green or resolution never reopens it',async()=>{
 await ok('sec','POST','/api/action/track/clear',{});
 const r=await ok('vol1','POST','/api/checkpoints/status',{id:cp1.id,state:'ROUGE',reason:'Spectateur sur la piste'});assert.equal(r.track,'FERMEE');
 assert.equal((await ok(null,'GET','/api/public/live')).trackSuspended,true);
 assert.notEqual((await call('vol1','POST','/api/checkpoints/status',{id:cp1.id,state:'VERT'})).status,200);
 const g=await ok('sec','POST','/api/checkpoints/status',{id:cp1.id,state:'VERT',operator:'vol1'});assert.equal(g.allGreen,true);assert.equal(g.track,'FERMEE');
 assert.equal((await ok('dora','POST','/api/action/run/authorize',{name:'B',number:'8',registration:true,documents:true,technical:true,briefing:true,physical:true,occupants:true,staff:true})).authorized,false);
 assert.equal((await call('dora','POST','/api/action/track/open',{reason:'x'})).status,403); // réouverture réservée
});
test('HTTP: radio floor, local ICE test mode and quality report',async()=>{
 await ok('vol1','POST','/api/radio/hello',{clientId:'client_vol1_0001'});await ok('dora','POST','/api/radio/hello',{clientId:'client_dora_0001'});
 await ok('vol1','POST','/api/radio/group/join',{clientId:'client_vol1_0001'});const j=await ok('dora','POST','/api/radio/group/join',{clientId:'client_dora_0001'});assert.equal(j.peers.length,1);
 const ice=await ok('vol1','GET','/api/radio/ice');assert.equal(ice.localTest,true);assert.deepEqual(ice.iceServers,[]);
 await ok('vol1','POST','/api/radio/floor/claim',{clientId:'client_vol1_0001'});
 assert.equal((await call('dora','POST','/api/radio/floor/claim',{clientId:'client_dora_0001'})).status,400);
 assert.equal((await call('vol1','POST','/api/radio/floor/claim',{clientId:'client_dora_0001'})).status,400); // identifiant d'un autre poste
 const seen=await ok('dora','GET','/api/radio/floor');assert.equal(seen.by,'vol1');assert.equal(seen.postId,cp1.id);
 assert.equal((await call('vol1','POST','/api/radio/rtc',{from:'client_vol1_0001',to:'client_dora_0001',kind:'offer'})).status,400); // pas d'appel privé initié par un bénévole
 await ok('vol1','POST','/api/radio/floor/release',{});
 await ok('vol1','POST','/api/radio/quality',{clientId:'client_vol1_0001',links:[{state:'connected',rttMs:40}]});
 assert.equal((await ok('dora','GET','/api/radio/quality')).posts[0].grade,'BONNE');
 assert.equal((await call('vol1','GET','/api/radio/quality')).status,403);
 assert.equal((await call('org','GET','/api/radio/state')).status,403);
});
test('HTTP: demo reset/import are refused in secured mode; audit journal is intact',async()=>{
 assert.equal((await call('dir','POST','/api/action/reset',{confirm:'EFFACER DEMO'})).status,400);
 assert.equal((await call('dir','POST','/api/import',{confirm:'IMPORTER DEMO',format:'neufvy-demo-v1',data:{mode:'DEMONSTRATION',records:{},runs:[],audit:[]}})).status,400);
 const v=await ok('dir','GET','/api/audit/verify');assert.equal(v.ok,true);assert.ok(v.entries>=15);
 assert.equal((await call('dora','GET','/api/audit/verify')).status,403);
 await ok('dir','POST','/api/auth/logout',{});assert.equal((await call('dir','GET','/api/state')).status,401);
});
