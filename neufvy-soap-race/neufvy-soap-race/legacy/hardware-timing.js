'use strict';
const crypto=require('node:crypto');
const phase3=require('../phase3');
const STATIONS=['DEPART','INTERMEDIAIRE','ARRIVEE'];
function ingest(db,payload,secret,audit){
 if(!secret||secret.length<32)throw Error('Clé matériel non configurée (32 caractères minimum)');
 const {station,runId,eventId,observedAt,signature}=payload||{};
 if(!STATIONS.includes(station)||typeof runId!=='string'||typeof eventId!=='string'||!/^[-\w]{8,100}$/.test(eventId))throw Error('Événement matériel invalide');
 if(typeof observedAt!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(observedAt)||!Number.isFinite(Date.parse(observedAt)))throw Error('Horodatage UTC millisecondes requis');
 const msg=[station,runId,eventId,observedAt].join('\n');
 const expected=crypto.createHmac('sha256',secret).update(msg).digest('hex');
 if(typeof signature!=='string'||!/^[a-f0-9]{64}$/.test(signature)||!crypto.timingSafeEqual(Buffer.from(expected,'hex'),Buffer.from(signature,'hex')))throw Error('Signature matérielle invalide');
 db.hardwareTiming??={events:[]};
 if(db.hardwareTiming.events.some(e=>e.eventId===eventId))throw Error('Événement matériel déjà reçu');
 const run=db.runs.find(r=>r.id===runId);if(!run)throw Error('Passage inconnu');
 const timestamp=Date.parse(observedAt),received=Date.now();
 if(timestamp>received+5000||timestamp<received-86400000)throw Error('Horodatage hors fenêtre');
 if(station==='INTERMEDIAIRE'){
   if(run.status!=='EN_PISTE'||!run.startAt)throw Error('Passage non en piste');
   if(run.intermediateAt)throw Error('Intermédiaire déjà enregistré');
   const duration=timestamp-Date.parse(run.startAt);
   if(duration<0)throw Error('Intermédiaire antérieur au départ');
   run.intermediateAt=observedAt;run.intermediateMs=duration;run.intermediateSource='CAPTEUR_SIGNE';
 }else{
   // Independent timestamp observation only: never triggers physical start/finish.
   if(station==='DEPART'&&!['EN_PISTE','ARRIVE_PROVISOIRE'].includes(run.status))throw Error('Départ non confirmé');
   if(station==='ARRIVEE'&&run.status!=='ARRIVE_PROVISOIRE')throw Error('Arrivée non confirmée');
   const s=phase3.ensure(db);
   if(!s.stations[station]||!s.stations[station].commonTimebaseVerified)throw Error('Station non vérifiée');
   if(s.observations.some(o=>o.runId===runId&&o.station===station))throw Error('Observation existante');
   s.observations.push({id:crypto.randomUUID(),runId,station,observedAt,clockId:s.stations[station].clockId,actor:'CAPTEUR',recordedAt:new Date().toISOString(),source:'CAPTEUR_SIGNE'});
 }
 const entry={station,runId,eventId,observedAt,receivedAt:new Date().toISOString()};db.hardwareTiming.events.push(entry);
 audit(db,'CAPTEUR','HARDWARE_TIMING_EVENT',entry);
 return {accepted:true,station,runId,eventId,automaticStart:false,automaticFinish:false,requiresHumanReview:true};
}
module.exports={ingest,STATIONS};
