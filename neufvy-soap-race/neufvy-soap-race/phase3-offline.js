'use strict';
/** Offline journal is a DRAFT ONLY. No departures, permissions or official timing. */
const {randomUUID}=require('node:crypto');
const ALLOWED=['DEPART','ARRIVEE'];
function draft(input){
  if(!input||!ALLOWED.includes(input.station))throw Error('Station invalide');
  if(typeof input.runId!=='string'||input.runId.trim().length<3)throw Error('Passage obligatoire');
  if(typeof input.observedAt!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(input.observedAt)||!Number.isFinite(Date.parse(input.observedAt)))throw Error('Horodatage UTC obligatoire');
  if(typeof input.operator!=='string'||input.operator.trim().length<3)throw Error('Opérateur obligatoire');
  return {id:randomUUID(),station:input.station,runId:input.runId.trim(),observedAt:input.observedAt,operator:input.operator.trim(),createdAt:new Date().toISOString(),status:'BROUILLON_HORS_LIGNE',official:false,departureAuthorized:false};
}
function reviewQueue(queue){
  if(!Array.isArray(queue))throw Error('Journal invalide');
  return {entries:queue.length,manualReconciliationRequired:true,automaticReplayAllowed:false,departureAuthorized:false,official:false};
}
module.exports={draft,reviewQueue};
