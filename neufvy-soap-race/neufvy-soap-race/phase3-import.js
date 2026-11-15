'use strict';
/** Human-reviewed intake only. This NEVER imports official timing or permits departures. */
const crypto=require('node:crypto');
const STATIONS=new Set(['DEPART','ARRIVEE']);
function ensure(db){if(!db.offlineIntake)db.offlineIntake={entries:[],decisions:[]};return db.offlineIntake}
function normalize(x){
 if(!x||typeof x!=='object'||!STATIONS.has(x.station))throw Error('Station invalide');
 const runId=String(x.runId||'').trim(),operator=String(x.operator||'').trim(),observedAt=x.observedAt;
 if(runId.length<3||runId.length>80||operator.length<3||operator.length>80)throw Error('Passage ou opérateur invalide');
 if(typeof observedAt!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(observedAt)||!Number.isFinite(Date.parse(observedAt)))throw Error('Horodatage UTC invalide');
 if(x.official===true||x.departureAuthorized===true||x.status&&x.status!=='BROUILLON_HORS_LIGNE')throw Error('Import réservé aux brouillons non officiels');
 return {station:x.station,runId,operator,observedAt};
}
function key(x){return crypto.createHash('sha256').update(JSON.stringify([x.station,x.runId,x.operator,x.observedAt])).digest('hex')}
function ingest(db,input,actor,audit){
 if(!['direction','securite'].includes(actor))throw Error('Habilitation insuffisante');
 if(!Array.isArray(input)||input.length<1||input.length>100)throw Error('Lot invalide (1 à 100)');
 // Validate entire batch before mutating state.
 const normalized=input.map(normalize),journal=ensure(db),seen=new Set(journal.entries.map(x=>x.id));
 const added=[],duplicates=[];
 for(const x of normalized){const id=key(x);if(seen.has(id)){duplicates.push(id);continue}seen.add(id);const entry={...x,id,receivedAt:new Date().toISOString(),status:'A_EXAMINER',official:false,departureAuthorized:false};journal.entries.push(entry);added.push(entry)}
 if(typeof audit==='function')audit(db,actor,'PHASE3_OFFLINE_INTAKE',{added:added.length,duplicates:duplicates.length});
 return {added,duplicates,manualReviewRequired:true,automaticReplay:false,official:false,departureAuthorized:false};
}
function decide(db,input,actor,audit){
 if(actor!=='direction')throw Error('Décision réservée à la direction');
 const journal=ensure(db),entry=journal.entries.find(x=>x.id===input?.id);
 if(!entry)throw Error('Brouillon introuvable');
 if(entry.status!=='A_EXAMINER')throw Error('Décision déjà prise');
 if(!['ACCEPTE_POUR_EXAMEN','REJETE'].includes(input.decision))throw Error('Décision invalide');
 const reason=String(input.reason||'').trim();if(reason.length<5||reason.length>500)throw Error('Motif obligatoire (5 à 500 caractères)');
 entry.status=input.decision;entry.reviewedAt=new Date().toISOString();entry.reviewedBy=actor;entry.reason=reason;
 journal.decisions.push({id:entry.id,decision:entry.status,at:entry.reviewedAt,actor,reason});
 if(typeof audit==='function')audit(db,actor,'PHASE3_OFFLINE_REVIEW',{id:entry.id,decision:entry.status});
 return {...entry,official:false,departureAuthorized:false,importedIntoTiming:false};
}
module.exports={ensure,normalize,key,ingest,decide};
