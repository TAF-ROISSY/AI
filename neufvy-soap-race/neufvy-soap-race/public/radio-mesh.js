'use strict';
/* V45 — Canal général audio : maillage WebRTC PERSISTANT.
   Les liaisons entre postes sont établies à l'entrée dans le canal, sans micro. Appuyer pour parler
   réserve le canal côté serveur puis branche le micro sur les liaisons déjà ouvertes : pas de
   négociation au moment de parler. Chaque poste n'écoute que le flux du locuteur désigné par le serveur.
   Ce module s'appuie sur les fonctions de radio.html ($, api, ensureMic, rtcId, token, connection).
   Limites : pas de SFU (9 postes au plus), non validé sur iPhone/Android réels, relais TURN requis hors
   essai local. La radio physique de sécurité reste obligatoire ; STOP COURSE ne passe pas par l'audio. */
const mesh=new Map(); // identifiant du poste distant -> liaison
const MAX_GROUP_PEERS=8,HEARTBEAT_MS=2000,RENEW_MS=4000,STATS_MS=5000,DOWN_GRACE_MS=5000,MAX_RETRIES=3;
let groupJoined=false,groupTalking=false,groupBusy=false,groupPressed=false,groupLoop=null,groupFailures=0,groupStream=null,groupIce=null,floorTimer=null,statsTimer=null,lastFloor={busy:false},iceFailures=0,reconnects=0,soundBlocked=false;
function groupStatus(message){$('groupStatus').textContent=message}
async function groupSignal(to,kind,payload){return api('group/signal',{from:rtcId,to,kind,payload})}
async function iceConfig(){
 if(!groupIce||Date.now()>groupIce.until){
  const ice=await api('ice');
  groupIce={config:{iceServers:ice.iceServers,iceTransportPolicy:ice.iceTransportPolicy||'relay'},until:ice.expiresAt?Date.parse(ice.expiresAt)-60000:Date.now()+300000,local:ice.localTest===true};
 }
 return groupIce.config;
}
function audioSender(item){return item.pc.getTransceivers().find(t=>t.receiver?.track?.kind==='audio')?.sender||null}
function applyFloor(){
 for(const item of mesh.values())if(item.audio)item.audio.muted=!(lastFloor.busy&&lastFloor.speakerClientId===item.to);
 if(groupTalking)return;
 if(!groupJoined)return;
 const linked=[...mesh.values()].filter(i=>i.pc.connectionState==='connected').length;
 const base=`Canal rejoint · ${linked}/${mesh.size} liaison(s) établie(s)`;
 groupStatus(lastFloor.busy&&lastFloor.speakerClientId!==rtcId?`🔊 ${lastFloor.by||'Un poste'} parle — ${base}`:soundBlocked?base+' · touchez « Activer le son »':base+' · maintenir pour parler');
}
function playAudio(a){a.play().then(()=>{soundBlocked=false;$('groupUnlock').hidden=true}).catch(()=>{soundBlocked=true;$('groupUnlock').hidden=false;applyFloor()})}
function dropLink(id){
 const item=mesh.get(id);if(!item)return;
 mesh.delete(id);clearTimeout(item.downTimer);
 try{item.pc.close()}catch{}
 item.audio?.remove();
}
async function link(to,initiator,retries=0){
 dropLink(to);
 if(mesh.size>=MAX_GROUP_PEERS)throw Error('Limite de 8 liaisons audio atteinte');
 const pc=new RTCPeerConnection(await iceConfig());
 const item={pc,to,initiator,pending:[],remoteReady:false,downTimer:null,audio:null,channel:null,retries};
 mesh.set(to,item);
 pc.onicecandidate=e=>{if(e.candidate)groupSignal(to,'ice',e.candidate.toJSON()).catch(()=>{})};
 pc.ontrack=e=>{
  if(!item.audio){const a=document.createElement('audio');a.id='audio-'+to;a.autoplay=true;a.playsInline=true;a.muted=true;$('groupAudio').append(a);item.audio=a}
  item.audio.srcObject=e.streams[0]||new MediaStream([e.track]);
  playAudio(item.audio);applyFloor();
 };
 const onChannel=ch=>{item.channel=ch;ch.onmessage=()=>groupHeartbeat()}; // « je parle » : vérifier aussitôt auprès du serveur
 pc.ondatachannel=e=>onChannel(e.channel);
 pc.onconnectionstatechange=()=>{
  if(mesh.get(to)!==item)return;
  const state=pc.connectionState;
  if(state==='connected'){clearTimeout(item.downTimer);item.downTimer=null;item.retries=0;applyFloor()}
  // Une coupure brève (changement de réseau) n'est pas une panne : on attend avant de reconstruire.
  if(state==='disconnected'&&!item.downTimer)item.downTimer=setTimeout(()=>recover(item),DOWN_GRACE_MS);
  if(state==='failed'){iceFailures++;recover(item)}
 };
 if(initiator){
  pc.addTransceiver('audio',{direction:'sendrecv'});
  onChannel(pc.createDataChannel('ptt'));
  const offer=await pc.createOffer();await pc.setLocalDescription(offer);
  await groupSignal(to,'offer',pc.localDescription.toJSON());
 }
 return item;
}
async function recover(item){
 if(mesh.get(item.to)!==item||!groupJoined)return;
 if(item.retries>=MAX_RETRIES){dropLink(item.to);groupStatus('Liaison audio impossible avec un poste : utiliser la radio physique');return}
 reconnects++;
 try{
  if(item.initiator)await link(item.to,true,item.retries+1);
  else{dropLink(item.to);await groupSignal(item.to,'hangup',{retry:true})} // le poste arrivé en dernier relancera
 }catch{dropLink(item.to)}
}
async function onGroupRTC(m){
 if(!groupJoined)return;
 const kind=m.kind.slice(6);
 try{
  if(kind==='hangup'){
   const item=mesh.get(m.from);
   if(item?.initiator&&m.payload?.retry&&item.retries<MAX_RETRIES){reconnects++;await link(m.from,true,item.retries+1)}
   else dropLink(m.from);
   return;
  }
  if(kind==='offer'){
   const item=await link(m.from,false);
   await item.pc.setRemoteDescription(m.payload);item.remoteReady=true;
   for(const t of item.pc.getTransceivers())t.direction='sendrecv';
   const answer=await item.pc.createAnswer();await item.pc.setLocalDescription(answer);
   await groupSignal(m.from,'answer',item.pc.localDescription.toJSON());
   for(const c of item.pending)await item.pc.addIceCandidate(c);item.pending=[];
   // Si ce poste est en train de parler, brancher le micro sur la nouvelle liaison.
   if(groupTalking&&groupStream)await audioSender(item)?.replaceTrack(groupStream.getAudioTracks()[0]);
   return;
  }
  const item=mesh.get(m.from);if(!item)return;
  if(kind==='answer'){await item.pc.setRemoteDescription(m.payload);item.remoteReady=true;for(const c of item.pending)await item.pc.addIceCandidate(c);item.pending=[];if(groupTalking&&groupStream)await audioSender(item)?.replaceTrack(groupStream.getAudioTracks()[0])}
  if(kind==='ice'){if(item.remoteReady)await item.pc.addIceCandidate(m.payload);else item.pending.push(m.payload)}
 }catch(e){dropLink(m.from);groupStatus('Échec de liaison audio : '+e.message)}
}
async function groupHeartbeat(){
 if(!groupJoined||!rtcId)return;
 try{
  const d=await api('group/participants?clientId='+encodeURIComponent(rtcId));
  groupFailures=0;lastFloor=d.floor;
  const present=new Set(d.listeners.map(l=>l.id));
  for(const id of [...mesh.keys()])if(!present.has(id))dropLink(id);
  if(groupTalking&&(!d.floor.busy||d.floor.speakerClientId!==rtcId)){await stopGroup(false);groupStatus('Parole rendue : durée maximale atteinte ou canal repris')}
  applyFloor();
 }catch(e){
  groupFailures++;groupStatus(`Liaison avec le serveur instable (${groupFailures}/3)`);
  if(groupFailures>=3){await leaveGroup(false);groupStatus('⛔ Canal déconnecté — appuyez sur « Rejoindre le canal audio ». Utilisez la radio physique.')}
 }
}
async function reportQuality(){
 if(!groupJoined||!rtcId)return;
 const links=[];
 for(const item of mesh.values()){
  const l={state:item.pc.iceConnectionState,relay:false,rttMs:null,lossPct:null,jitterMs:null};
  try{
   const stats=await item.pc.getStats();
   for(const s of stats.values()){
    if(s.type==='candidate-pair'&&s.nominated&&s.state==='succeeded'){if(Number.isFinite(s.currentRoundTripTime))l.rttMs=Math.round(s.currentRoundTripTime*1000);l.relay=stats.get(s.localCandidateId)?.candidateType==='relay'}
    if(s.type==='inbound-rtp'&&s.kind==='audio'){const total=(s.packetsReceived||0)+(s.packetsLost||0);if(total>0)l.lossPct=Math.round(1000*(s.packetsLost||0)/total)/10;if(Number.isFinite(s.jitter))l.jitterMs=Math.round(s.jitter*1000)}
   }
  }catch{}
  links.push(l);
 }
 try{await api('quality',{clientId:rtcId,links,iceFailures,reconnects})}catch{}
 if(window.radioCanTarget)try{renderQuality(await api('quality'))}catch{}
}
function renderQuality(q){
 const list=$('quality');list.replaceChildren();
 const label={BONNE:'🟢 bonne',EN_COURS:'🟡 en cours',DEGRADEE:'🔴 dégradée',SANS_LIAISON:'⚪ sans liaison'};
 for(const p of q.posts){
  const rtts=p.links.map(l=>l.rttMs).filter(Number.isFinite),loss=p.links.map(l=>l.lossPct).filter(Number.isFinite);
  const li=document.createElement('li');
  li.textContent=`${p.name} (${p.role}) — ${label[p.grade]||p.grade} · ${p.links.length} liaison(s)`+(rtts.length?` · latence max ${Math.max(...rtts)} ms`:'')+(loss.length?` · pertes max ${Math.max(...loss)} %`:'')+(p.iceFailures?` · ${p.iceFailures} échec(s) ICE`:'');
  list.append(li);
 }
 if(!q.posts.length)list.append(Object.assign(document.createElement('li'),{textContent:'Aucun poste dans le canal audio'}));
}
async function joinGroup(){
 if(!rtcId)throw Error('Connectez votre poste radio');
 if(connection)throw Error('Terminez l’appel individuel');
 const joined=await api('group/join',{clientId:rtcId});
 groupJoined=true;groupFailures=0;
 clearInterval(groupLoop);groupLoop=setInterval(groupHeartbeat,HEARTBEAT_MS);
 clearInterval(statsTimer);statsTimer=setInterval(reportQuality,STATS_MS);
 $('groupTalk').disabled=false;$('groupLeave').disabled=false;
 groupStatus('Canal rejoint — établissement des liaisons…');
 for(const p of joined.peers.slice(0,MAX_GROUP_PEERS))try{await link(p.id,true)}catch(e){groupStatus('Liaison impossible : '+e.message)}
 await groupHeartbeat();
}
$('groupJoin').onclick=async()=>{try{await joinGroup()}catch(e){groupStatus(e.message)}};
$('groupUnlock').onclick=()=>{for(const item of mesh.values())if(item.audio)playAudio(item.audio)};
function stopMic(){if(groupStream){groupStream.getTracks().forEach(t=>t.stop());groupStream=null}}
async function startGroup(){
 if(groupBusy||groupTalking||!groupJoined)return;
 groupBusy=true;
 try{
  if(connection)throw Error('Terminez l’appel individuel');
  const lease=await api('floor/claim',{clientId:rtcId}); // refusé si un autre poste parle
  if(!groupPressed){await api('floor/release',{}).catch(()=>{});return}
  groupStream=await ensureMic();
  if(!groupPressed){stopMic();await api('floor/release',{}).catch(()=>{});return}
  const track=groupStream.getAudioTracks()[0];
  for(const item of mesh.values()){await audioSender(item)?.replaceTrack(track);if(item.channel?.readyState==='open')item.channel.send('talk')}
  groupTalking=true;lastFloor=lease;
  clearInterval(floorTimer);
  floorTimer=setInterval(async()=>{
   try{const renewed=await api('floor/claim',{clientId:rtcId});if(Date.parse(renewed.expiresAt)-Date.now()<1500){await stopGroup();groupStatus('Parole rendue : durée maximale de 60 s atteinte')}}
   catch{await stopGroup(false);groupStatus('Parole perdue : liaison avec le serveur interrompue')}
  },RENEW_MS);
  groupStatus('🔴 À L’ANTENNE — relâchez pour couper le micro');
 }catch(e){await stopGroup();groupStatus(e.message)}
 finally{groupBusy=false}
}
async function stopGroup(release=true){
 groupPressed=false;
 const was=groupTalking;groupTalking=false;
 clearInterval(floorTimer);floorTimer=null;
 for(const item of mesh.values())try{await audioSender(item)?.replaceTrack(null)}catch{}
 stopMic();
 if(release&&was&&token)try{await api('floor/release',{})}catch{}
 if(was){lastFloor={busy:false};applyFloor()}
}
async function leaveGroup(notify=true){
 clearInterval(groupLoop);groupLoop=null;clearInterval(statsTimer);statsTimer=null;
 await stopGroup(notify);
 for(const id of [...mesh.keys()]){if(notify)groupSignal(id,'hangup',null).catch(()=>{});dropLink(id)}
 groupJoined=false;lastFloor={busy:false};
 $('groupTalk').disabled=true;$('groupLeave').disabled=true;
 if(notify&&rtcId)try{await api('group/leave',{clientId:rtcId})}catch{}
 groupStatus('Canal audio déconnecté');
}
$('groupLeave').onclick=()=>leaveGroup();
const talk=$('groupTalk');
talk.addEventListener('pointerdown',e=>{e.preventDefault();try{talk.setPointerCapture(e.pointerId)}catch{}groupPressed=true;startGroup()});
for(const ev of ['pointerup','pointercancel','lostpointercapture'])talk.addEventListener(ev,()=>stopGroup());
talk.addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat){e.preventDefault();groupPressed=true;startGroup()}});
talk.addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();stopGroup()}});
talk.addEventListener('contextmenu',e=>e.preventDefault());
// Onglet masqué ou écran verrouillé : couper le micro (les navigateurs mobiles suspendent l'audio en arrière-plan).
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopGroup();else if(groupJoined)groupHeartbeat()});
