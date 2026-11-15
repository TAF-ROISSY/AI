'use strict';
const {randomUUID}=require('node:crypto');
function ensure(db){db.phase3??={stations:{},observations:[],reviews:[]};db.phase3.corrections??=[];return db.phase3}
function propose(db,input,actor,audit){
 if(!['direction','depart','arrivee'].includes(actor))throw Error('Habilitation insuffisante');
 const p=ensure(db),original=p.observations.find(o=>o.id===input.observationId);
 if(!original)throw Error('Observation originale introuvable');
 if(actor!=='direction'&&actor!==(original.station==='DEPART'?'depart':'arrivee'))throw Error('Station non autorisée');
 if(p.corrections.some(c=>c.observationId===original.id&&c.status==='EN_ATTENTE'))throw Error('Correction déjà en attente');
 const proposedAt=String(input.proposedAt||'');
 if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(proposedAt)||!Number.isFinite(Date.parse(proposedAt)))throw Error('Horodatage UTC invalide');
 const reason=String(input.reason||'').trim();if(reason.length<15)throw Error('Justification détaillée obligatoire');
 const c={id:randomUUID(),observationId:original.id,runId:original.runId,station:original.station,originalAt:original.observedAt,proposedAt,reason,proposedBy:actor,status:'EN_ATTENTE',createdAt:new Date().toISOString()};
 p.corrections.push(c);audit(db,actor,'PHASE3_CORRECTION_PROPOSED',{id:c.id,observationId:c.observationId});return c;
}
function decide(db,input,actor,audit){
 if(actor!=='direction')throw Error('Validation direction obligatoire');
 const p=ensure(db),c=p.corrections.find(x=>x.id===input.id);
 if(!c||c.status!=='EN_ATTENTE')throw Error('Correction indisponible');
 if(c.proposedBy===actor)throw Error('Seconde validation indépendante obligatoire');
 if(input.approve!==true&&input.approve!==false)throw Error('Décision explicite obligatoire');
 const reason=String(input.reason||'').trim();if(reason.length<10)throw Error('Motif de décision obligatoire');
 c.status=input.approve?'APPROUVEE':'REJETEE';if(input.approve){for(const review of p.reviews||[]){if(review.runId===c.runId&&review.status==='REVUE_HUMAINE_SIMULATION'){review.status='INVALIDE_APRES_CORRECTION';review.invalidatedByCorrectionId=c.id}}}c.decidedAt=new Date().toISOString();c.decidedBy=actor;c.decisionReason=reason;
 audit(db,actor,'PHASE3_CORRECTION_DECIDED',{id:c.id,status:c.status});return c;
}
function effective(db,runId){const p=ensure(db);return p.observations.filter(o=>o.runId===runId).map(o=>{const approved=p.corrections.filter(c=>c.observationId===o.id&&c.status==='APPROUVEE').at(-1);return {...o,effectiveAt:approved?.proposedAt||o.observedAt,corrected:Boolean(approved),correctionId:approved?.id||null}})}
module.exports={ensure,propose,decide,effective};
