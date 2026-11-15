'use strict';
// Canal général collectif (V45) : maillage WebRTC PERSISTANT entre les postes présents.
// Les liaisons sont négociées à l'entrée dans le canal, sans micro ; la prise de parole (bail du canal,
// radio-floor.js) branche ensuite le micro sur les liaisons déjà établies. Le serveur ne transporte
// jamais d'audio : il relaie des messages SDP/ICE authentifiés entre membres du canal.
// Règle anti-collision : seul le poste arrivé en dernier propose (offer) aux postes déjà présents.
const {randomUUID}=require('node:crypto');
const rtc=require('./radio-signaling');
const floor=require('./radio-floor');
const rooms=new Map();
const MAX_LISTENERS=8,TTL=30000;
let order=0;
function prune(now=Date.now()){for(const [k,v] of rooms)if(now-v.seen>TTL||!rtc.lookup(k)){rooms.delete(k);floor.dropClient(k)}}
function identity(person,id){const p=rtc.client(person,String(id||''));if(!p)throw Error('Poste radio non connecté');return p}
function others(id){return [...rooms.values()].filter(x=>x.id!==id).slice(0,MAX_LISTENERS).map(x=>({id:x.id}))}
function join(person,id){
 const p=identity(person,id);prune();
 const known=rooms.get(id);
 if(!known&&rooms.size>=MAX_LISTENERS+1)throw Error('Canal collectif complet');
 // Une ré-entrée repasse en dernier : ce poste renégociera vers tous les autres.
 rooms.set(id,{id,person:{name:p.name,role:p.role},seen:Date.now(),order:++order});
 return {joined:true,expiresInSeconds:30,peers:others(id)};
}
function participants(person,id){
 identity(person,id);const now=Date.now();prune(now);
 const mine=rooms.get(id);if(!mine)throw Error('Rejoindre le canal général');
 mine.seen=now;
 return {listeners:others(id),floor:floor.visible(person,now)};
}
function leave(person,id){identity(person,id);rooms.delete(id);floor.dropClient(id);return {left:true}}
function signal(person,input){
 prune();
 const from=identity(person,input.from),to=rtc.lookup(String(input.to||''));
 if(!to)throw Error('Destinataire hors ligne');
 if(from.id===to.id)throw Error('Destinataire invalide');
 const src=rooms.get(from.id),dest=rooms.get(to.id);
 if(!src||!dest||Date.now()-src.seen>TTL||Date.now()-dest.seen>TTL)throw Error('Poste hors canal');
 const kind=String(input.kind||'');
 if(!['offer','answer','ice','hangup'].includes(kind))throw Error('Signal collectif invalide');
 if(kind==='offer'&&src.order<dest.order)throw Error('Offre réservée au dernier poste arrivé');
 if(kind==='answer'&&src.order>dest.order)throw Error('Réponse réservée au poste déjà présent');
 const payload=input.payload??null;
 if(JSON.stringify(payload).length>16000)throw Error('Signal trop volumineux');
 rtc.enqueue(to.id,{id:randomUUID(),from:from.id,kind:'group-'+kind,payload,at:new Date().toISOString()});
 return {queued:true};
}
function size(){prune();return rooms.size}
function reset(){rooms.clear();order=0}
module.exports={join,leave,participants,signal,size,reset,MAX_LISTENERS};
