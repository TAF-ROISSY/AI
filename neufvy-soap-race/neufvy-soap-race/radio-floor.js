'use strict';
// Arbitrage du canal général (push-to-talk) : un seul émetteur. Le bail est éphémère, en mémoire,
// et n'autorise jamais un départ. STOP COURSE ne dépend pas de ce module.
const LEASE_MS=12000;     // sans renouvellement, la parole est rendue
const MAX_TALK_MS=60000;  // durée maximale d'une prise de parole, renouvellements compris (micro bloqué)
let floor=null;
function state(now=Date.now()){
 if(floor&&floor.expiresAt<=now)floor=null;
 return floor?{busy:true,by:floor.name,role:floor.role,postId:floor.postId,speakerClientId:floor.clientId,since:new Date(floor.since).toISOString(),expiresAt:new Date(floor.expiresAt).toISOString()}:{busy:false};
}
function visible(person,now=Date.now()){
 const current=state(now);
 if(!current.busy)return current;
 // Un bénévole ne voit ni le nom ni le secteur d'un autre poste ; seul l'identifiant technique opaque
 // du flux audio autorisé lui est communiqué (nécessaire pour n'écouter que le locuteur légitime).
 if(person?.role==='checkpoint'&&(floor.name!==person.name||floor.role!==person.role))return {busy:true,by:'Autre poste',speakerClientId:current.speakerClientId,expiresAt:current.expiresAt};
 return current;
}
function claim(person,postId,now=Date.now(),clientId=null){
 if(!person?.name||!['checkpoint','depart','arrivee','direction','securite'].includes(person.role))throw Error('Opérateur non autorisé');
 const current=state(now);
 if(current.busy){
  if(floor.name!==person.name||floor.role!==person.role||floor.postId!==(postId||null))throw Error('Canal général occupé');
  if(floor.clientId&&clientId&&floor.clientId!==clientId)throw Error('Canal général occupé');
  // Renouvellement par le locuteur, plafonné à MAX_TALK_MS depuis la prise de parole.
  floor.expiresAt=Math.min(now+LEASE_MS,floor.since+MAX_TALK_MS);
  if(clientId)floor.clientId=clientId;
  return visible(person,now);
 }
 floor={name:person.name,role:person.role,postId:postId||null,clientId:clientId||null,since:now,expiresAt:now+LEASE_MS};
 return visible(person,now);
}
function release(person,now=Date.now()){state(now);if(!floor)return state(now);if(floor.name!==person?.name||floor.role!==person?.role)throw Error('Seul le locuteur peut libérer le canal');floor=null;return state(now)}
// Libération technique quand le poste du locuteur quitte le canal (jamais déclenchée par un autre opérateur).
function dropClient(clientId){if(floor&&clientId&&floor.clientId===clientId)floor=null}
function reset(){floor=null}
module.exports={claim,release,state,visible,dropClient,reset,LEASE_MS,MAX_TALK_MS};
