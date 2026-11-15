/* Public display: read-only, no operator credentials or commands. */
/* V45 : écart à l'intermédiaire, temps final du dernier passage, classement par catégorie, podium animé.
   Règle constante : en cas de doute (connexion perdue, course suspendue, temps non établi), afficher
   l'état et jamais un temps. */
const el=id=>document.getElementById(id);
let snapshot=null,received=0,requestId=0,mediaKey='',podiumKey='';
function time(ms){if(!Number.isFinite(ms)||ms<0)return '—';const c=Math.floor(ms/60000),s=Math.floor(ms%60000/1000),h=Math.floor(ms%1000/10);return `${String(c).padStart(2,'0')}:${String(s).padStart(2,'0')}.${String(h).padStart(2,'0')}`}
function gap(ms){const a=Math.abs(ms);return (ms<0?'−':'+')+(a/1000).toFixed(2)+' s'}
function node(tag,text,cls){const n=document.createElement(tag);n.textContent=String(text??'');if(cls)n.className=cls;return n}
function row(values){const tr=document.createElement('tr');for(const v of values)tr.append(node('td',v));return tr}
function renderMedia(team){
 const media=el('media');
 const videoUrl=LiveReliability.safeMediaUrl(team?.video),photoUrl=LiveReliability.safeMediaUrl(team?.photo);
 const key=videoUrl||photoUrl||'';
 if(key===mediaKey)return;
 mediaKey=key;media.replaceChildren();
 if(videoUrl){const v=document.createElement('video');v.src=videoUrl;v.autoplay=true;v.muted=true;v.loop=true;v.playsInline=true;media.append(v)}
 else if(photoUrl){const img=document.createElement('img');img.src=photoUrl;img.alt='Photo autorisée de l’équipe';media.append(img)}
}
function renderPodium(d){
 const show=d.official&&d.podium?.length>0;
 el('podium').classList.toggle('hidden',!show);
 const key=show?JSON.stringify(d.podium):'';
 if(key===podiumKey)return; // ne pas relancer l'animation à chaque rafraîchissement
 podiumKey=key;
 const box=el('podiumRows');box.replaceChildren();
 if(!show)return;
 // Ordre d'affichage 2 · 1 · 3, comme un podium réel.
 for(const rank of [2,1,3]){const item=d.podium.find(x=>x.rank===rank);if(!item)continue;const step=node('div','','step r'+rank);step.append(node('b',['','🥇','🥈','🥉'][rank]),node('span',item.vehicle),document.createElement('br'),node('span',time(item.scoreMs)));box.append(step)}
}
function renderFinish(d,racing){
 const f=d.lastFinish,box=el('finish');
 const show=Boolean(f)&&!racing&&!d.trackSuspended&&!d.official; // résultats officiels : le podium remplace l'arrivée provisoire
 box.classList.toggle('hidden',!show);
 if(!show)return;
 const team=d.teams.find(x=>x.number===f.number);
 const established=f.timingState==='PROVISOIRE'&&Number.isFinite(f.elapsedMs);
 box.classList.toggle('pending',!established);
 el('finishTeam').textContent=team?.name||f.vehicle;
 el('finishTime').textContent=established?time(f.elapsedMs):'TEMPS EN VALIDATION';
 el('finishRank').textContent=established?(f.rank?`Rang provisoire : ${f.rank}`:'Temps provisoire')+(Number.isFinite(f.intermediateMs)?` · intermédiaire ${time(f.intermediateMs)}`:''):'Le temps sera publié après vérification par la direction de course';
}
function renderStandings(d){
 const rows=el('rows');rows.replaceChildren();
 for(const item of d.standings)rows.append(row([item.rank,item.vehicle,item.category,time(item.scoreMs)]));
 const box=el('categories');box.replaceChildren();
 const groups=Object.entries(d.standingsByCategory||{});
 if(groups.length<2)return; // une seule catégorie : le tableau général suffit
 for(const [category,list] of groups){
  box.append(node('h3',category));
  const table=document.createElement('table'),body=document.createElement('tbody');
  for(const item of list)body.append(row([item.categoryRank,item.vehicle,time(item.scoreMs)]));
  table.append(body);box.append(table);
 }
}
function render(d){
 snapshot=d;received=Date.now();
 el('alert').textContent='COURSE SUSPENDUE';el('alert').classList.toggle('hidden',!d.trackSuspended);
 el('status').textContent=d.trackSuspended?'COURSE SUSPENDUE':d.official?'RÉSULTATS OFFICIELS':'LIVE · PROVISOIRE';
 const r=d.live,team=d.teams.find(x=>x.number===r?.number);
 const racing=r?.status==='EN_PISTE';
 el('presentation').classList.toggle('hidden',racing||(!r&&Boolean(d.lastFinish)&&!d.trackSuspended));
 el('race').classList.toggle('hidden',!racing);
 el('team').textContent=team?.name||r?.vehicle||'En attente de l’équipe';
 el('desc').textContent=[team?.pilot&&`Pilote : ${team.pilot}`,team?.category,team?.description].filter(Boolean).join(' · ');
 renderMedia(team);
 el('racer').textContent=team?.name||r?.vehicle||'';
 el('split').textContent='Intermédiaire : '+(Number.isFinite(r?.intermediateMs)?time(r.intermediateMs):'en attente');
 const delta=el('delta'),hasDelta=racing&&Number.isFinite(r?.splitDeltaMs);
 delta.textContent=hasDelta?`Écart au meilleur intermédiaire : ${gap(r.splitDeltaMs)}`:'';
 delta.className='delta'+(hasDelta?(r.splitDeltaMs<=0?' ahead':' behind'):'');
 el('confidence').textContent=racing&&d.timingConfidence!=='FIABLE'?'Synchronisation des postes dégradée : chronomètre indicatif':'';
 el('rankTitle').textContent=d.official?'CLASSEMENT OFFICIEL':'CLASSEMENT PROVISOIRE';
 renderPodium(d);renderFinish(d,racing);renderStandings(d);
 const splits=el('splitRows');splits.replaceChildren();
 for(const item of d.splitLeaders||[])splits.append(row([item.rank,item.vehicle,time(item.intermediateMs)]));
}
function offline(){
 el('status').textContent='CONNEXION PERDUE · TEMPS NON FIABLE';
 el('alert').textContent='AFFICHAGE INDISPONIBLE';el('alert').classList.remove('hidden');
 el('finish').classList.add('hidden');
}
function tick(){const v=LiveReliability.clockView(snapshot,received);if(v.state==='OFFLINE')offline();el('clock').textContent=v.text}
async function poll(){
 const id=++requestId;
 try{const res=await fetch('/api/public/live',{cache:'no-store'});if(!res.ok)throw Error('HTTP '+res.status);const data=await res.json();if(id!==requestId)return;render(data)}
 catch{if(id!==requestId)return;offline();snapshot=null}
}
setInterval(tick,50);setInterval(poll,1000);poll();
