'use strict';
// Métriques de qualité des liaisons WebRTC, déclarées par chaque navigateur (getStats).
// Indicatif seulement : aide au diagnostic du PC COURSE, jamais un critère d'ouverture de piste.
const TTL=30000,MAX_CLIENTS=64;
const ICE_STATES=['new','checking','connected','completed','disconnected','failed','closed'];
const reports=new Map();
function num(v,min,max){const n=Number(v);return Number.isFinite(n)&&n>=min&&n<=max?n:null}
function prune(now){for(const [k,v] of reports)if(now-v.at>TTL)reports.delete(k)}
function report(person,clientId,input,now=Date.now()){
 if(!person?.name||!person?.role)throw Error('Session radio invalide');
 if(!/^[a-zA-Z0-9_-]{8,80}$/.test(String(clientId||'')))throw Error('Identifiant client invalide');
 prune(now);
 if(!reports.has(clientId)&&reports.size>=MAX_CLIENTS)throw Error('Trop de postes déclarés');
 const links=Array.isArray(input?.links)?input.links.slice(0,8).map(l=>({state:ICE_STATES.includes(l?.state)?l.state:'new',relay:l?.relay===true,rttMs:num(l?.rttMs,0,60000),lossPct:num(l?.lossPct,0,100),jitterMs:num(l?.jitterMs,0,60000)})):[];
 const item={name:person.name,role:person.role,at:now,links,iceFailures:num(input?.iceFailures,0,100000)??0,reconnects:num(input?.reconnects,0,100000)??0};
 reports.set(clientId,item);
 return {stored:true,links:links.length};
}
function grade(item){
 if(!item.links.length)return 'SANS_LIAISON';
 if(item.links.some(l=>['failed','disconnected','closed'].includes(l.state)))return 'DEGRADEE';
 if(item.links.some(l=>(l.rttMs??0)>400||(l.lossPct??0)>5))return 'DEGRADEE';
 return item.links.every(l=>['connected','completed'].includes(l.state))?'BONNE':'EN_COURS';
}
// Réservé aux PC COURSE : les bénévoles ne voient pas l'état des autres postes.
function summary(person,now=Date.now()){
 if(!['depart','arrivee','direction','securite'].includes(person?.role))throw Error('Habilitation insuffisante pour cette opération');
 prune(now);
 return {at:new Date(now).toISOString(),advisoryOnly:true,posts:[...reports.values()].map(r=>({name:r.name,role:r.role,ageMs:now-r.at,grade:grade(r),links:r.links,iceFailures:r.iceFailures,reconnects:r.reconnects}))};
}
function reset(){reports.clear()}
module.exports={report,summary,reset};
