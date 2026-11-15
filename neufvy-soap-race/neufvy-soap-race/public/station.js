'use strict';
/* Station de chronométrage manuelle (V45).
   - Horloge : rafales de mesures client/serveur toutes les 15 s ; la mesure de plus faible latence est
     transmise au serveur, qui calcule décalage, incertitude et dérive. L'horloge utilisée est monotone
     (performance.now), insensible à un changement d'heure de l'appareil entre deux mesures.
   - Appui : l'instant est pris à l'enfoncement du bouton. Le même appui est renvoyé avec le même
     identifiant en cas de coupure réseau (idempotent) : il ne peut pas créer deux horodatages. */
const $=id=>document.getElementById(id);
const LABEL={DEPART:'DÉPART',INTERMEDIAIRE:'INTERMÉDIAIRE',ARRIVEE:'ARRIVÉE'};
const SYNC_EVERY_MS=15000,RUNS_EVERY_MS=2000,BURST=5;
let shownRunId=null,session=null,station='DEPART',current=null,clockState=null,syncTimer=null,runsTimer=null,sending=false,lastSyncOk=0;
const nowMs=()=>Math.round(performance.timeOrigin+performance.now());
function deviceId(){let id=null;try{id=localStorage.getItem('nsr-station-device')}catch{}if(!id||!/^[A-Za-z0-9_-]{8,80}$/.test(id)){id='poste_'+Array.from(crypto.getRandomValues(new Uint8Array(8)),x=>x.toString(16).padStart(2,'0')).join('');try{localStorage.setItem('nsr-station-device',id)}catch{}}return id}
const DEVICE=deviceId();
function fmt(ms){if(!Number.isFinite(ms)||ms<0)return '—';const m=Math.floor(ms/60000),s=Math.floor(ms%60000/1000),c=Math.floor(ms%1000/10);return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}.${String(c).padStart(2,'0')}`}
async function api(url,body,timeoutMs=5000){
 const ctl=new AbortController(),t=setTimeout(()=>ctl.abort(),timeoutMs);
 try{
  const res=await fetch(url,{method:body?'POST':'GET',headers:{'content-type':'application/json','x-station-device':DEVICE,...(session?{'x-session-token':session.token}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store',signal:ctl.signal});
  const data=await res.json().catch(()=>({}));
  if(!res.ok){const e=Error(data.error||'Erreur '+res.status);e.status=res.status;throw e}
  return data;
 }finally{clearTimeout(t)}
}
function setStatus(text,kind=''){$('status').textContent=text;$('status').dataset.kind=kind}
function renderClock(){
 const el=$('clock');
 const stale=!clockState||Date.now()-lastSyncOk>120000;
 const state=stale?'NON_FIABLE':clockState.confidence;
 el.dataset.state=state;
 el.textContent=state==='FIABLE'?'✔ Horloge fiable':state==='DEGRADEE'?'⚠ Horloge dégradée':'✖ Horloge NON fiable';
 $('clockMeta').textContent=clockState&&!stale?`Incertitude ±${Math.round(clockState.uncertaintyMs)} ms · latence ${Math.round(clockState.rttMs)} ms · dernière mesure il y a ${Math.round((Date.now()-lastSyncOk)/1000)} s`+(clockState.driftMsPerMin!==null?` · dérive ${clockState.driftMsPerMin} ms/min`:''):'Aucune synchronisation valide. Vérifiez le réseau.';
 renderTap();
}
function clockUsable(){return clockState&&Date.now()-lastSyncOk<120000&&clockState.confidence!=='NON_FIABLE'}
function renderTap(){
 const tap=$('tap');
 tap.textContent=LABEL[station];
 const hasRun=current&&!current.done;
 // À l'arrivée, l'appui reste possible sans horloge fiable : la caisse est arrivée, mais aucun temps ne sera établi.
 const allowed=hasRun&&!sending&&(clockUsable()||station==='ARRIVEE');
 tap.disabled=!allowed;
 tap.classList.toggle('uncertain',hasRun&&!clockUsable()&&station==='ARRIVEE');
 if(hasRun&&!clockUsable()&&!sending)setStatus(station==='ARRIVEE'?'Horloge non fiable : l’arrivée sera enregistrée SANS temps.':'Horloge non fiable : appui bloqué.','error');
}
async function syncClock(){
 if(!session)return;
 try{
  const samples=[];
  for(let i=0;i<BURST;i++){const a=nowMs(),t=await api('/api/manual-time',null,2500),b=nowMs();samples.push({clientSend:a,clientReceive:b,serverTime:t.serverTime,proof:t.proof,rtt:b-a})}
  samples.sort((x,y)=>x.rtt-y.rtt);
  const best=samples[0];
  clockState=await api('/api/manual/clock',{station,clientSend:best.clientSend,clientReceive:best.clientReceive,serverTime:best.serverTime,proof:best.proof},2500);
  lastSyncOk=Date.now();
 }catch(e){
  if(e.status===401){return leave('Session expirée : reconnectez-vous.')}
  if(clockState)clockState={...clockState,confidence:Date.now()-lastSyncOk>45000?'DEGRADEE':clockState.confidence};
 }
 renderClock();
}
async function loadRuns(){
 if(!session||sending)return;
 try{
  const d=await api('/api/manual/runs?station='+station,null,3000);
  const next=d.active[0]||null;
  if(next&&next.id!==shownRunId){shownRunId=next.id;setStatus('')} // nouveau passage : effacer le message du précédent
  current=next;
  $('run').textContent=current?`N° ${current.number} — ${current.vehicle}`+(current.done?' · déjà horodaté':''):station==='DEPART'?'Aucun départ autorisé par le PC COURSE':'Aucune caisse en piste';
  const rows=$('recent');rows.replaceChildren();
  for(const r of d.recent){const tr=document.createElement('tr');for(const v of [r.number,r.vehicle,fmt(r.intermediateMs),r.timingState==='NON_ETABLI'?'à valider':fmt(r.elapsedMs)]){const td=document.createElement('td');td.textContent=v;tr.append(td)}rows.append(tr)}
  renderTap();
 }catch(e){
  if(e.status===401)return leave('Session expirée : reconnectez-vous.');
  current=null;$('run').textContent='Liaison avec le PC COURSE perdue';renderTap();
 }
}
async function press(){
 if(sending||!current||current.done)return;
 const clientAt=nowMs(); // instant de l'appui, avant tout traitement
 const run=current,eventId='evt_'+Array.from(crypto.getRandomValues(new Uint8Array(12)),x=>x.toString(16).padStart(2,'0')).join('');
 sending=true;renderTap();setStatus('Enregistrement…');
 if(navigator.vibrate)navigator.vibrate(60);
 let lastError=null;
 for(let attempt=1;attempt<=6;attempt++){
  try{
   const ev=await api('/api/manual/event',{station,runId:run.id,clientAt,eventId},4000);
   setStatus(ev.synchronized===false?'Arrivée enregistrée SANS temps : validation par la direction requise.':`${LABEL[station]} enregistré pour le n° ${run.number} · provisoire`,ev.synchronized===false?'error':'ok');
   lastError=null;break;
  }catch(e){
   lastError=e;
   if(e.status&&e.status<500)break; // refus du serveur : ne pas insister
   setStatus(`Réseau instable, nouvel envoi du même appui (${attempt}/6)…`,'error');
   await new Promise(r=>setTimeout(r,700*attempt));
  }
 }
 if(lastError)setStatus((lastError.status?'Refusé : ':'NON TRANSMIS : ')+lastError.message+(lastError.status?'':' — prévenez le PC COURSE par radio.'),'error');
 sending=false;await loadRuns();
}
function leave(message){
 clearInterval(syncTimer);clearInterval(runsTimer);session=null;clockState=null;current=null;
 $('work').classList.add('hidden');$('loginCard').classList.remove('hidden');$('loginStatus').textContent=message||'';
}
async function enter(s){
 session=s;station=$('station').value;
 $('loginCard').classList.add('hidden');$('work').classList.remove('hidden');
 $('post').textContent=`Poste ${LABEL[station]} · opérateur ${session.username}`;
 setStatus('');renderClock();
 await syncClock();await loadRuns();
 clearInterval(syncTimer);clearInterval(runsTimer);
 syncTimer=setInterval(syncClock,SYNC_EVERY_MS);runsTimer=setInterval(loadRuns,RUNS_EVERY_MS);
}
$('login').onclick=async()=>{
 $('loginStatus').textContent='Connexion…';
 try{const s=await NsrSession.login($('user').value,$('pass').value);$('pass').value='';$('loginStatus').textContent='';await enter(s)}
 catch(e){$('loginStatus').textContent=e.message}
};
$('logout').onclick=async()=>{await NsrSession.logout();leave('Poste quitté.')};
$('tap').addEventListener('pointerdown',e=>{e.preventDefault();press()});
$('tap').addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat){e.preventDefault();press()}});
setInterval(()=>{if(session)renderClock()},1000);
// Au retour au premier plan (écran rallumé), resynchroniser immédiatement.
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&session){syncClock();loadRuns()}});
