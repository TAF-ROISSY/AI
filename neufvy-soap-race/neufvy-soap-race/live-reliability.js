'use strict';
// Presentation only. No safety control or official time calculation.
const MAX_AGE_MS=6000;
function clockView(snapshot, receivedAt, now=Date.now()) {
 if (!snapshot || !Number.isFinite(receivedAt) || !Number.isFinite(now) || now < receivedAt || now-receivedAt>MAX_AGE_MS)
   return {state:'OFFLINE', text:'—', elapsedMs:null};
 if (snapshot.trackSuspended) return {state:'SUSPENDED',text:'—',elapsedMs:null};
 const run=snapshot.live;
 if (!run || run.status!=='EN_PISTE') return {state:'IDLE',text:'—',elapsedMs:null};
 const server=Date.parse(snapshot.serverTime),start=Date.parse(run.startAt);
 if (!Number.isFinite(server)||!Number.isFinite(start)||start>server+1000)
   return {state:'INVALID',text:'—',elapsedMs:null};
 const elapsedMs=Math.max(0,server-start+now-receivedAt);
 return {state:'RUNNING',text:format(elapsedMs),elapsedMs};
}
function format(ms){if(!Number.isFinite(ms)||ms<0)return '—';const c=Math.floor(ms/60000),s=Math.floor(ms%60000/1000),h=Math.floor(ms%1000/10);return `${String(c).padStart(2,'0')}:${String(s).padStart(2,'0')}.${String(h).padStart(2,'0')}`}
function safeMediaUrl(url, origin) {
 if(typeof url!=='string'||url.length>2048)return null;
 try {const parsed=new URL(url,origin);const base=new URL(origin);return (parsed.protocol==='https:'||(parsed.protocol==='http:'&&parsed.origin===base.origin))?parsed.href:null;}catch{return null;}
}
module.exports={clockView,safeMediaUrl,format,MAX_AGE_MS};
