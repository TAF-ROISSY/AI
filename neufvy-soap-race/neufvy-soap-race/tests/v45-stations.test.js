'use strict';
// V45 : chaîne départ -> intermédiaire -> arrivée par trois stations humaines, sans capteur.
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../manual-stations'),core=require('../core'),live=require('../live-show'),audit=require('../audit-log');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const T0=1800000000000;
const dep={role:'depart',name:'dora',deviceId:'tab-depart'},mid={role:'technique',name:'tom',deviceId:'tel-milieu'},arr={role:'arrivee',name:'ali',deviceId:'tab-arrivee'};
const checks={registration:true,documents:true,technical:true,briefing:true,physical:true,occupants:true,staff:true};
const ops={start:(d,id,r)=>core.start(d,id,r),finish:(d,id,r)=>core.finish(d,id,r)};
function ready(){const db=core.fresh();db.track.state='OUVERTE';db.track.clearConfirmed=true;db.criticalPostsCovered=true;db.timing.syncVerified=true;db.timing.backupVerified=true;const r=core.authorize(db,{name:'Bolide',number:'7',...checks},'depart');assert.equal(r.authorized,true);return {db,id:r.run.id}}
// offset = écart serveur - client ; rtt de 20 ms -> incertitude 10 ms
function sync(db,station,who,now,offset=0,rtt=20){return m.clock(db,station,who,{clientSend:now-offset-rtt,clientReceive:now-offset,serverTime:now-rtt/2},now)}
function syncAll(db,now){sync(db,'DEPART',dep,now,500);sync(db,'INTERMEDIAIRE',mid,now,-300);sync(db,'ARRIVEE',arr,now,1200)}
const noAudit=()=>{};

test('V45: full chain produces provisional split and final time with clock uncertainty',()=>{
 const {db,id}=ready();syncAll(db,T0);
 m.record(db,'DEPART',dep,id,{clientAt:T0+1000-500,eventId:'evt-depart-1'},noAudit,T0+1040,ops);
 const run=db.runs.find(r=>r.id===id);
 assert.equal(run.status,'EN_PISTE');assert.equal(Date.parse(run.startAt),T0+1000);assert.equal(run.startSource,'STATION_MANUELLE');
 m.record(db,'INTERMEDIAIRE',mid,id,{clientAt:T0+21000+300},noAudit,T0+21030,ops);
 assert.equal(run.intermediateMs,20000);
 m.record(db,'ARRIVEE',arr,id,{clientAt:T0+43500-1200},noAudit,T0+43560,ops);
 assert.equal(run.status,'ARRIVE_PROVISOIRE');assert.equal(run.elapsedMs,42500);
 assert.equal(run.timing.state,'PROVISOIRE');assert.equal(run.timing.certified,false);assert.equal(run.timing.uncertaintyMs,20);
 const v=m.view(db,id);assert.equal(v.totalMs,42500);assert.equal(v.intermediateMs,20000);assert.equal(v.official,false);
 assert.equal(core.standings(db)[0].scoreMs,42500);
});
test('V45: station press never bypasses the safety gates',()=>{
 const {db,id}=ready();syncAll(db,T0);core.stopTrack(db,'securite','test');
 assert.throws(()=>m.record(db,'DEPART',dep,id,{clientAt:T0-500},noAudit,T0+10,ops));
 assert.equal(db.runs.find(r=>r.id===id).status,'AUTORISATION_ANNULEE');assert.equal(m.ensure(db).events.length,0);
});
test('V45: start refused when another station is not synchronised (fail closed)',()=>{
 const {db,id}=ready();sync(db,'DEPART',dep,T0,500);sync(db,'INTERMEDIAIRE',mid,T0,-300);
 assert.throws(()=>m.record(db,'DEPART',dep,id,{clientAt:T0-500},noAudit,T0+10,ops),/ARRIVEE non synchronisée/);
 assert.equal(db.runs.find(r=>r.id===id).status,'AUTORISE');
});
test('V45: start refused with stale or imprecise clock',()=>{
 const {db,id}=ready();syncAll(db,T0);
 assert.throws(()=>m.record(db,'DEPART',dep,id,{clientAt:T0+130000-500},noAudit,T0+130000,ops),/insuffisante/);
 const b=ready();sync(b.db,'DEPART',dep,T0,0,400);sync(b.db,'INTERMEDIAIRE',mid,T0);sync(b.db,'ARRIVEE',arr,T0);
 assert.throws(()=>m.record(b.db,'DEPART',dep,b.id,{clientAt:T0},noAudit,T0+10,ops),/insuffisante/);
});
test('V45: one device cannot use the synchronisation of another device',()=>{
 const {db,id}=ready();syncAll(db,T0);
 assert.throws(()=>m.record(db,'DEPART',{...dep,deviceId:'autre-tablette'},id,{clientAt:T0-500},noAudit,T0+10,ops),/insuffisante/);
});
test('V45: repeated press with same eventId is idempotent, a different press is refused',()=>{
 const {db,id}=ready();syncAll(db,T0);
 const first=m.record(db,'DEPART',dep,id,{clientAt:T0-500,eventId:'evt-depart-1'},noAudit,T0+10,ops);
 const again=m.record(db,'DEPART',dep,id,{clientAt:T0+4000,eventId:'evt-depart-1'},noAudit,T0+4500,ops);
 assert.equal(again.duplicate,true);assert.equal(again.id,first.id);assert.equal(Date.parse(db.runs[0].startAt),T0);
 assert.throws(()=>m.record(db,'DEPART',dep,id,{clientAt:T0+5000,eventId:'evt-depart-2'},noAudit,T0+5500,ops),/déjà enregistré/);
 assert.equal(m.ensure(db).events.length,1);
});
test('V45: split before start or without running car is refused',()=>{
 const {db,id}=ready();syncAll(db,T0);
 assert.throws(()=>m.record(db,'INTERMEDIAIRE',mid,id,{clientAt:T0+300},noAudit,T0+10,ops),/non en piste/);
 m.record(db,'DEPART',dep,id,{clientAt:T0+2000-500},noAudit,T0+2010,ops);
 assert.throws(()=>m.record(db,'INTERMEDIAIRE',mid,id,{clientAt:T0+1000+300},noAudit,T0+2020,ops),/antérieur/);
 assert.equal(db.runs[0].intermediateMs,undefined);
});
test('V45: arrival with unreliable clock closes the run but invents no time',()=>{
 const {db,id}=ready();syncAll(db,T0);
 m.record(db,'DEPART',dep,id,{clientAt:T0-500},noAudit,T0+10,ops);
 const e=m.record(db,'ARRIVEE',arr,id,{clientAt:T0+200000},noAudit,T0+200000,ops); // synchronisation périmée
 const run=db.runs[0];
 assert.equal(run.status,'ARRIVE_PROVISOIRE');assert.equal(run.elapsedMs,null);assert.equal(run.timing.state,'NON_ETABLI');assert.equal(e.at,null);assert.equal(e.synchronized,false);
 assert.equal(core.standings(db).length,0);assert.throws(()=>core.approveRanking(db,'direction'),/incomplets/);
 assert.equal(m.view(db,id).totalMs,null);
 // La direction peut ensuite établir un temps par correction motivée.
 core.correctRun(db,id,{elapsedMs:43000,reason:'Temps relevé au chronomètre de secours'},'direction');assert.equal(core.standings(db)[0].scoreMs,43000);
});
test('V45: roles are bound to their station',()=>{
 const {db,id}=ready();syncAll(db,T0);
 assert.throws(()=>m.clock(db,'ARRIVEE',dep,{clientSend:0,clientReceive:10,serverTime:5},10),/non autorisée/);
 assert.throws(()=>m.record(db,'DEPART',arr,id,{clientAt:T0},noAudit,T0,ops),/non autorisée/);
});
test('V45: strict clock requires a server-issued time reference',()=>{
 const db=core.fresh();const now=Date.now();
 assert.throws(()=>m.clock(db,'DEPART',dep,{clientSend:now-20,clientReceive:now,serverTime:now-10,proof:'0'.repeat(64)},now,{strict:true}),/authentique/);
 const t=m.issueTime(now-10);
 assert.equal(m.clock(db,'DEPART',dep,{clientSend:now-20,clientReceive:now,serverTime:t.serverTime,proof:t.proof},now,{strict:true}).confidence,'FIABLE');
 const old=m.issueTime(now-60000);
 assert.throws(()=>m.clock(db,'DEPART',dep,{clientSend:now-60010,clientReceive:now-59990,serverTime:old.serverTime,proof:old.proof},now,{strict:true}),/périmée/);
});
test('V45: confidence degrades with age and reports drift',()=>{
 const db=core.fresh();sync(db,'DEPART',dep,T0,500);
 assert.equal(m.stationConfidence(db,'DEPART',T0+1000).state,'FIABLE');
 assert.equal(m.stationConfidence(db,'DEPART',T0+60000).state,'DEGRADEE');
 assert.equal(m.stationConfidence(db,'DEPART',T0+121000).state,'NON_FIABLE');
 const r=sync(db,'DEPART',dep,T0+60000,530); // l'horloge du poste a dérivé de 30 ms en une minute
 assert.equal(r.driftMsPerMin,30);
 assert.equal(m.chainConfidence(db,T0+60000).state,'NON_FIABLE'); // deux stations jamais synchronisées
});
test('V45: public live state carries split delta, last finish and confidence without operator data',()=>{
 const {db,id}=ready();const now=Date.now();syncAll(db,now);
 db.runs.push({id:'old',number:'3',vehicle:'Ancien',status:'ARRIVE_PROVISOIRE',elapsedMs:50000,intermediateMs:21000,finishAt:new Date(now-3600000).toISOString()});
 m.record(db,'DEPART',dep,id,{clientAt:now-30000-500},noAudit,now-30000+5,ops);
 m.record(db,'INTERMEDIAIRE',mid,id,{clientAt:now-10000+300},noAudit,now-10000+5,ops);
 let p=live.publicState(db,now);
 assert.equal(p.live.intermediateMs,20000);assert.equal(p.live.splitDeltaMs,-1000);assert.equal(p.timingConfidence,'FIABLE');
 m.record(db,'ARRIVEE',arr,id,{clientAt:now-1000-1200},noAudit,now-995,ops);
 p=live.publicState(db,now);
 assert.equal(p.lastFinish.elapsedMs,29000);assert.equal(p.lastFinish.rank,1);assert.equal(p.lastFinish.timingState,'PROVISOIRE');
 const text=JSON.stringify(p);for(const secret of ['dora','tom','ali','tab-depart','offsetMs'])assert.equal(text.includes(secret),false);
});
test('V45: append-only audit journal detects tampering',()=>{
 const file=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'nsr-audit-')),'a.jsonl');
 const j=audit.open(file);j.append({action:'A'});j.append({action:'B'});j.append({action:'C'});
 assert.deepEqual({ok:audit.verify(file).ok,entries:audit.verify(file).entries},{ok:true,entries:3});
 const again=audit.open(file);again.append({action:'D'});assert.equal(audit.verify(file).entries,4);
 const lines=fs.readFileSync(file,'utf8').trim().split('\n');
 fs.writeFileSync(file,[lines[0],lines[2],lines[3]].join('\n')+'\n');assert.equal(audit.verify(file).ok,false);
 fs.writeFileSync(file,lines.join('\n').replace('"action":"B"','"action":"X"')+'\n');const v=audit.verify(file);assert.equal(v.ok,false);assert.equal(v.brokenAt,2);
});
