'use strict';
// Read-only diagnostics: never grants a departure, validates a run, or alters race state.
const STATIONS=['DEPART','INTERMEDIAIRE','ARRIVEE'];
function inspect(db,now=Date.now()){
 if(!Number.isFinite(now))throw Error('Horloge de référence invalide');
 const events=db.hardwareTiming?.events||[];
 const stations=db.phase3?.stations||{};
 const observations=db.phase3?.observations||[];
 const issues=[];
 for(const id of ['DEPART','ARRIVEE']){
  const s=stations[id];
  if(!s?.commonTimebaseVerified||!s?.independentBackupVerified)issues.push({code:'STATION_NON_VERIFIEE',station:id});
  else if(!Number.isFinite(Date.parse(s.verifiedAt))||Date.parse(s.verifiedAt)>now)issues.push({code:'VERIFICATION_HORLOGE_INVALIDE',station:id});
 }
 const ids=new Set();
 for(const e of events){
  if(ids.has(e.eventId))issues.push({code:'EVENEMENT_DUPLIQUE',eventId:e.eventId});
  ids.add(e.eventId);
  if(!STATIONS.includes(e.station)||!Number.isFinite(Date.parse(e.observedAt)))issues.push({code:'EVENEMENT_INVALIDE',eventId:e.eventId});
 }
 const runs=[];
 for(const r of db.runs||[]){
  const e=events.filter(x=>x.runId===r.id);
  const o=observations.filter(x=>x.runId===r.id);
  const flags=[];
  if(e.filter(x=>x.station==='INTERMEDIAIRE').length>1)flags.push('INTERMEDIAIRES_MULTIPLES');
  if(r.intermediateAt&&r.startAt&&Date.parse(r.intermediateAt)<Date.parse(r.startAt))flags.push('INTERMEDIAIRE_AVANT_DEPART');
  const start=o.find(x=>x.station==='DEPART');const finish=o.find(x=>x.station==='ARRIVEE');
  if(start&&finish&&Date.parse(finish.observedAt)<=Date.parse(start.observedAt))flags.push('ARRIVEE_AVANT_DEPART');
  if(r.intermediateAt&&start&&Date.parse(r.intermediateAt)<Date.parse(start.observedAt))flags.push('INTERMEDIAIRE_AVANT_OBSERVATION_DEPART');
  if(r.intermediateAt&&finish&&Date.parse(r.intermediateAt)>Date.parse(finish.observedAt))flags.push('INTERMEDIAIRE_APRES_OBSERVATION_ARRIVEE');
  if(flags.length){runs.push({runId:r.id,flags});issues.push({code:'PASSAGE_INCOHERENT',runId:r.id})}
 }
 return {generatedAt:new Date(now).toISOString(),status:issues.length?'A_VERIFIER':'AUCUNE_ANOMALIE_DETECTEE',issues,runs,checked:{hardwareEvents:events.length,runs:(db.runs||[]).length},advisoryOnly:true,authorizesDeparture:false,certifiesTiming:false};
}
module.exports={inspect};
