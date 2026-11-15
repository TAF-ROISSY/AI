'use strict';
// Chronométrage par trois stations HUMAINES (DEPART / INTERMEDIAIRE / ARRIVEE). Aucune cellule, aucun capteur.
// Ce module horodate des appuis d'opérateurs ; il ne rouvre jamais la piste et ne contourne aucun contrôle
// de départ : le départ réel passe toujours par ops.start (core.start + checkpoints), qui échoue fermé.
// Les temps produits sont PROVISOIRES et NON CERTIFIÉS : l'incertitude publiée est celle de l'horloge,
// elle n'inclut pas le temps de réaction humain.
const crypto=require('node:crypto');
const {randomUUID}=crypto;

const STATIONS=['DEPART','INTERMEDIAIRE','ARRIVEE'];
const ROLES={DEPART:['depart','direction'],INTERMEDIAIRE:['technique','direction'],ARRIVEE:['arrivee','direction']};
const MAX_AGE_MS=120000;          // au-delà, la synchronisation est périmée
const FRESH_AGE_MS=45000;         // en-deçà, elle est considérée fraîche
const MAX_RTT_MS=2000;            // mesure refusée au-delà
const MAX_UNCERTAINTY_MS=150;     // horodatage refusé au-delà
const GOOD_UNCERTAINTY_MS=75;
const MAX_SKEW_MS=10000;          // écart maximal entre appui compensé et réception serveur
const HISTORY=12;
const PROOF_KEY=crypto.randomBytes(32);

function ensure(db){db.manualStations??={events:[],clockChecks:[]};return db.manualStations}
// Compatibilité : `actor` peut être un rôle (chaîne) ou {role,name,deviceId}.
function who(actor){
 if(actor&&typeof actor==='object')return {role:String(actor.role||''),name:String(actor.name||actor.role||''),device:String(actor.deviceId||'default').slice(0,80)};
 return {role:String(actor||''),name:String(actor||''),device:'default'};
}
function allowed(station,w){if(!STATIONS.includes(station)||!ROLES[station].includes(w.role))throw Error('Station non autorisée')}

// Preuve que `serverTime` a bien été émis par ce serveur (un client ne peut pas inventer la référence).
function issueTime(now=Date.now()){return {serverTime:now,proof:crypto.createHmac('sha256',PROOF_KEY).update(String(now)).digest('hex')}}
function verifyTime(serverTime,proof){
 if(!Number.isFinite(serverTime)||typeof proof!=='string'||!/^[a-f0-9]{64}$/.test(proof))return false;
 const expected=crypto.createHmac('sha256',PROOF_KEY).update(String(serverTime)).digest();
 return crypto.timingSafeEqual(expected,Buffer.from(proof,'hex'));
}

function clock(db,station,actor,input,now=Date.now(),options={}){
 const w=who(actor);allowed(station,w);
 const clientSend=Number(input.clientSend),clientReceive=Number(input.clientReceive),serverTime=Number(input.serverTime);
 if(![clientSend,clientReceive,serverTime].every(Number.isFinite)||clientReceive<clientSend)throw Error('Mesure horloge invalide');
 if(options.strict){
  if(!verifyTime(serverTime,input.proof))throw Error('Référence serveur non authentique');
  if(Math.abs(now-serverTime)>15000)throw Error('Mesure horloge périmée');
 }
 const rtt=clientReceive-clientSend,offset=serverTime-(clientSend+clientReceive)/2;
 if(rtt>MAX_RTT_MS||rtt<0)throw Error('Latence trop élevée');
 const s=ensure(db);
 const previous=s.clockChecks.find(c=>c.station===station&&c.actor===w.name&&(c.device||'default')===w.device);
 const history=[...(previous?.history||[]),{at:now,offsetMs:offset,rttMs:rtt}].slice(-HISTORY);
 // Dérive : pente de l'écart entre la plus ancienne et la plus récente mesure (ms par minute).
 const first=history[0],span=now-first.at;
 const driftMsPerMin=span>=20000?(offset-first.offsetMs)/(span/60000):null;
 const record={station,actor:w.name,role:w.role,device:w.device,rttMs:rtt,offsetMs:offset,uncertaintyMs:rtt/2,driftMsPerMin,checkedAt:now,samples:history.length,history};
 s.clockChecks=s.clockChecks.filter(c=>c!==previous);s.clockChecks.push(record);
 return {...publicCheck(record,now),offsetMs:offset};
}
// Incertitude effective = demi-latence de la mesure + dérive estimée depuis la mesure.
function effectiveUncertainty(check,now){
 const age=Math.max(0,now-check.checkedAt);
 const drift=Number.isFinite(check.driftMsPerMin)?Math.abs(check.driftMsPerMin)*age/60000:0;
 return check.uncertaintyMs+drift;
}
function confidence(check,now=Date.now()){
 if(!check)return {state:'NON_FIABLE',reason:'Aucune synchronisation'};
 const ageMs=now-check.checkedAt,uncertaintyMs=effectiveUncertainty(check,now);
 if(ageMs>=MAX_AGE_MS)return {state:'NON_FIABLE',reason:'Synchronisation périmée',ageMs,uncertaintyMs};
 if(uncertaintyMs>MAX_UNCERTAINTY_MS)return {state:'NON_FIABLE',reason:'Incertitude trop élevée',ageMs,uncertaintyMs};
 if(ageMs<=FRESH_AGE_MS&&uncertaintyMs<=GOOD_UNCERTAINTY_MS)return {state:'FIABLE',ageMs,uncertaintyMs};
 return {state:'DEGRADEE',reason:ageMs>FRESH_AGE_MS?'Resynchronisation en retard':'Latence élevée',ageMs,uncertaintyMs};
}
function publicCheck(check,now){
 const c=confidence(check,now);
 return {station:check.station,actor:check.actor,device:check.device,rttMs:check.rttMs,uncertaintyMs:Math.round(c.uncertaintyMs*10)/10,driftMsPerMin:check.driftMsPerMin===null?null:Math.round(check.driftMsPerMin*100)/100,samples:check.samples,checkedAt:check.checkedAt,ageMs:c.ageMs,confidence:c.state,reason:c.reason||null};
}
function findCheck(s,station,w,now){return s.clockChecks.find(x=>x.station===station&&x.actor===w.name&&(x.device||'default')===w.device&&now-x.checkedAt<MAX_AGE_MS)}
// Meilleure synchronisation valide d'une station, tous appareils confondus.
function stationConfidence(db,station,now=Date.now()){
 const order={FIABLE:0,DEGRADEE:1,NON_FIABLE:2};
 const all=ensure(db).clockChecks.filter(c=>c.station===station).map(c=>confidence(c,now));
 return all.sort((a,b)=>order[a.state]-order[b.state])[0]||confidence(null,now);
}
function chainConfidence(db,now=Date.now()){
 const stations=Object.fromEntries(STATIONS.map(s=>[s,stationConfidence(db,s,now).state]));
 const worst=Object.values(stations).includes('NON_FIABLE')?'NON_FIABLE':Object.values(stations).includes('DEGRADEE')?'DEGRADEE':'FIABLE';
 return {state:worst,stations};
}

function record(db,station,actor,runId,input,audit,now=Date.now(),ops=null){
 const w=who(actor);allowed(station,w);
 const s=ensure(db),run=db.runs?.find(x=>x.id===runId);if(!run)throw Error('Passage inconnu');
 const eventId=input.eventId==null?null:String(input.eventId);
 if(eventId!==null&&!/^[A-Za-z0-9_-]{8,80}$/.test(eventId))throw Error('Identifiant d’événement invalide');
 const existing=s.events.find(e=>e.runId===runId&&e.station===station);
 // Idempotence : la répétition du même appui (même eventId) renvoie l'événement d'origine sans rien modifier.
 if(existing&&eventId&&existing.eventId===eventId)return {...existing,duplicate:true};
 if(existing)throw Error('Passage déjà enregistré');
 const integrate=Boolean(ops);
 const check=findCheck(s,station,w,now);
 const uncertainty=check?effectiveUncertainty(check,now):Infinity;
 const clientAt=Number(input.clientAt);
 const compensated=check?clientAt+check.offsetMs:NaN;
 const synced=Boolean(check)&&uncertainty<=MAX_UNCERTAINTY_MS&&Number.isFinite(clientAt)&&Math.abs(now-compensated)<=MAX_SKEW_MS&&compensated<=now+uncertainty+250;
 // Arrivée intégrée : la caisse est physiquement arrivée, l'état de la course doit le refléter même si
 // l'horloge n'est pas fiable. Dans ce cas AUCUN temps n'est produit (pas de valeur inventée).
 const degradedFinish=integrate&&station==='ARRIVEE'&&!synced;
 if(!synced&&!degradedFinish){
  if(!check||uncertainty>MAX_UNCERTAINTY_MS)throw Error('Synchronisation horloge insuffisante');
  throw Error('Horodatage incohérent');
 }
 const atMs=synced?Math.round(compensated):null;
 if(integrate){
  if(station==='DEPART'){
   if(run.status!=='AUTORISE')throw Error(run.status==='EN_PISTE'?'Départ déjà déclenché':'Départ non autorisé');
   for(const other of ['INTERMEDIAIRE','ARRIVEE'])if(stationConfidence(db,other,now).state==='NON_FIABLE')throw Error('Station '+other+' non synchronisée : départ interdit');
   ops.start(db,runId,w.role); // tous les contrôles de sécurité ; lève une erreur si une condition manque
   run.startAt=new Date(atMs).toISOString();run.startSource='STATION_MANUELLE';
  }else if(station==='INTERMEDIAIRE'){
   if(run.status!=='EN_PISTE'||!run.startAt)throw Error('Passage non en piste');
   if(run.intermediateAt)throw Error('Intermédiaire déjà enregistré');
   const split=atMs-Date.parse(run.startAt);
   if(!Number.isFinite(split)||split<=0)throw Error('Intermédiaire antérieur au départ');
   run.intermediateAt=new Date(atMs).toISOString();run.intermediateMs=split;run.intermediateSource='STATION_MANUELLE';
  }else{
   if(run.status!=='EN_PISTE')throw Error(run.status==='ARRIVE_PROVISOIRE'?'Arrivée déjà enregistrée':'Passage non en piste');
   const startEvent=s.events.find(e=>e.runId===runId&&e.station==='DEPART'&&e.at);
   ops.finish(db,runId,w.role);
   const serverObservedElapsedMs=run.elapsedMs;
   const elapsed=synced?atMs-Date.parse(run.startAt):NaN;
   const ordered=synced&&elapsed>0&&(!run.intermediateAt||atMs>Date.parse(run.intermediateAt));
   if(ordered&&startEvent){
    run.finishAt=new Date(atMs).toISOString();run.elapsedMs=elapsed;run.finishSource='STATION_MANUELLE';
    run.timing={source:'STATIONS_MANUELLES',state:'PROVISOIRE',startUncertaintyMs:startEvent.uncertaintyMs,finishUncertaintyMs:uncertainty,uncertaintyMs:Math.round((startEvent.uncertaintyMs+uncertainty)*10)/10,certified:false,note:'Incertitude d’horloge uniquement ; temps de réaction humain non inclus'};
   }else{
    // Temps non établi : validation humaine obligatoire (correction motivée par la direction).
    run.elapsedMs=null;run.finishSource='ARRIVEE_SANS_TEMPS';
    run.timing={source:'STATIONS_MANUELLES',state:'NON_ETABLI',reason:!synced?'Horloge de la station ARRIVEE non fiable':!startEvent?'Départ non horodaté par la station DEPART':'Ordre des horodatages incohérent',serverObservedElapsedMs,certified:false};
   }
  }
 }else{
  // Mode historique (sans intégration) : horodatage d'un passage déjà confirmé dans le journal.
  if(station==='DEPART'&&run.status!=='EN_PISTE')throw Error('Départ non autorisé ou non confirmé');
  if(station==='ARRIVEE'&&run.status!=='ARRIVE_PROVISOIRE')throw Error('Arrivée non confirmée');
 }
 const event={id:randomUUID(),eventId,runId,station,actor:w.role,operator:w.name,device:w.device,at:synced?new Date(atMs).toISOString():null,uncertaintyMs:synced?uncertainty:null,recordedAt:new Date(now).toISOString(),source:'OPERATEUR_MANUEL',provisional:true,synchronized:synced};
 s.events.push(event);audit(db,w.name,'MANUAL_STATION_EVENT',{id:event.id,runId,station,synchronized:synced});
 return event;
}

function view(db,runId){
 const events=ensure(db).events.filter(e=>e.runId===runId);
 const find=s=>events.find(e=>e.station===s&&e.at);
 const a=find('DEPART'),m=find('INTERMEDIAIRE'),z=find('ARRIVEE');
 const t=e=>Date.parse(e.at);
 const split=a&&m?t(m)-t(a):null,total=a&&z?t(z)-t(a):null;
 const valid=(!a||!m||t(m)>t(a))&&(!m||!z||t(z)>t(m))&&(!a||!z||t(z)>t(a));
 const uncertaintyMs=a&&z?Math.round((a.uncertaintyMs+z.uncertaintyMs)*10)/10:null;
 return {runId,events,intermediateMs:valid?split:null,totalMs:valid?total:null,uncertaintyMs:valid?uncertaintyMs:null,consistent:valid,official:false,certified:false,warning:'Chronométrage manuel provisoire : validation humaine requise'};
}
// État des trois postes pour le PC COURSE (aucune donnée de mesure brute).
function status(db,now=Date.now()){
 const s=ensure(db);
 return {at:new Date(now).toISOString(),chain:chainConfidence(db,now),stations:STATIONS.map(st=>({station:st,...stationConfidence(db,st,now),devices:s.clockChecks.filter(c=>c.station===st).map(c=>publicCheck(c,now))})),thresholds:{maxAgeMs:MAX_AGE_MS,maxUncertaintyMs:MAX_UNCERTAINTY_MS},certifiesTiming:false};
}
// Passages proposés à un poste : uniquement ce qui lui est utile, sans données personnelles.
function runsFor(db,station){
 const s=ensure(db);
 const wanted=station==='DEPART'?['AUTORISE']:['EN_PISTE'];
 const pick=r=>({id:r.id,number:String(r.number??''),vehicle:String(r.vehicle??''),status:r.status,done:s.events.some(e=>e.runId===r.id&&e.station===station)});
 const active=(db.runs||[]).filter(r=>wanted.includes(r.status)).map(pick);
 const recent=(db.runs||[]).filter(r=>s.events.some(e=>e.runId===r.id&&e.station===station)).slice(0,5).map(r=>({...pick(r),...summary(db,r)}));
 return {station,active,recent};
}
function summary(db,run){return {intermediateMs:Number.isFinite(run.intermediateMs)?run.intermediateMs:null,elapsedMs:Number.isFinite(run.elapsedMs)?run.elapsedMs:null,timingState:run.timing?.state||null,uncertaintyMs:run.timing?.uncertaintyMs??null}}

module.exports={STATIONS,ROLES,MAX_AGE_MS,MAX_UNCERTAINTY_MS,ensure,issueTime,verifyTime,clock,record,view,confidence,stationConfidence,chainConfidence,status,runsFor};
