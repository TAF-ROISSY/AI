'use strict';
// Ephemeral WebRTC signaling. No audio is stored or transported by this server.
const {randomUUID}=require('node:crypto');
const clients=new Map(),messages=new Map(),calls=new Map();
const TTL=30000,MAX=100;
function prune(now=Date.now()){for(const [id,p] of clients)if(now-p.seen>TTL){clients.delete(id);messages.delete(id);for(const [key,call] of calls)if(call.a===id||call.b===id)calls.delete(key)}}
function register(person,postIds,clientId){prune();if(!/^[a-zA-Z0-9_-]{8,80}$/.test(String(clientId||'')))throw Error('Identifiant client invalide');const existing=clients.get(clientId);if(existing&&(existing.name!==person.name||existing.role!==person.role))throw Error('Identifiant client déjà utilisé');const p={id:clientId,name:person.name,role:person.role,posts:postIds,seen:Date.now()};clients.set(clientId,p);return {id:p.id,expiresInSeconds:30};}
function authorizedSender(person,from){const p=clients.get(from);if(!p||p.name!==person.name||p.role!==person.role)throw Error('Session radio invalide');return p}
function callKey(a,b){return [a,b].sort().join('::')}
function signal(person,input){
 prune();const from=authorizedSender(person,String(input.from||'')),to=String(input.to||''),dest=clients.get(to);
 if(!dest||to===from.id)throw Error('Destinataire hors ligne');
 const kind=String(input.kind||'');if(!['offer','answer','ice','hangup'].includes(kind))throw Error('Type de signal invalide');
 const payload=input.payload;if(JSON.stringify(payload??null).length>16000)throw Error('Signal trop volumineux');
 const key=callKey(from.id,to),active=calls.get(key);
 if(kind==='offer'){
  if(!['depart','arrivee','direction','securite'].includes(from.role))throw Error('Communication interdite');
  if(active)throw Error('Appel déjà en cours');
  if([...calls.values()].some(c=>[c.a,c.b].includes(from.id)||[c.a,c.b].includes(to)))throw Error('Poste occupé');
  calls.set(key,{a:from.id,b:to,initiator:from.id,created:Date.now()});
 }else{
  if(!active)throw Error('Aucun appel autorisé entre ces postes');
  if(kind==='answer'&&from.id===active.initiator)throw Error('Réponse réservée au destinataire');
  if(Date.now()-active.created>120000){calls.delete(key);throw Error('Appel expiré')}
 }
 const item={id:randomUUID(),from:from.id,fromName:from.name,fromRole:from.role,fromPosts:from.posts,kind,payload:payload??null,at:new Date().toISOString()};
 const queue=messages.get(to)||[];queue.push(item);messages.set(to,queue.slice(-MAX));
 if(kind==='hangup')calls.delete(key);
 return {queued:true};
}
function poll(person,id){prune();authorizedSender(person,id);const peers=[...clients.values()].filter(x=>x.id!==id&&(person.role!=='checkpoint'||['depart','arrivee','direction','securite'].includes(x.role))).map(x=>({id:x.id,name:x.name,role:x.role,posts:x.posts}));const inbox=messages.get(id)||[];messages.set(id,[]);return {peers,inbox};}
function client(person,id){prune();return authorizedSender(person,id)}
function lookup(id){prune();return clients.get(id)||null}
function enqueue(to,item){const q=messages.get(to)||[];q.push(item);messages.set(to,q.slice(-MAX))}
function reset(){clients.clear();messages.clear();calls.clear()}
module.exports={register,signal,poll,client,lookup,enqueue,reset};
