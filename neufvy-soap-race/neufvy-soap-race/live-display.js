'use strict';
// Pure presentation rules. Never grants track clearance or changes a run.
function time(ms){if(!Number.isFinite(ms)||ms<0)return '—';const c=Math.floor(ms/60000),s=Math.floor(ms%60000/1000),h=Math.floor(ms%1000/10);return `${String(c).padStart(2,'0')}:${String(s).padStart(2,'0')}.${String(h).padStart(2,'0')}`}
function presentation(state,now=Date.now(),lastReceived=now){
 const stale=!Number.isFinite(lastReceived)||now-lastReceived>6000||lastReceived>now+1000;
 const suspended=Boolean(state?.trackSuspended);
 const run=state?.live;
 const running=run?.status==='EN_PISTE';
 const elapsed=running&&run.startAt?Math.max(0,Date.parse(state.serverTime)-Date.parse(run.startAt)+now-lastReceived):null;
 return {stale,suspended,running,showTimer:running&&!stale&&!suspended&&Number.isFinite(elapsed),elapsedMs:elapsed,status:stale?'CONNEXION PERDUE · TEMPS NON FIABLE':suspended?'COURSE SUSPENDUE':state?.official?'RÉSULTATS OFFICIELS':'LIVE · PROVISOIRE'};
}
function splitLeaders(runs){return (runs||[]).filter(r=>Number.isFinite(r.intermediateMs)&&r.intermediateMs>=0).sort((a,b)=>a.intermediateMs-b.intermediateMs).slice(0,3).map((r,i)=>({rank:i+1,number:String(r.number),vehicle:r.vehicle,intermediateMs:r.intermediateMs}));}
module.exports={time,presentation,splitLeaders};
