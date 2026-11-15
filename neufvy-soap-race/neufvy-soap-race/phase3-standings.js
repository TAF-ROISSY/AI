'use strict';
/** Provisional timing-based standings, never an official result or real-race authorization. */
const {review}=require('./phase3');
const CATEGORIES=new Set(['ENFANT','ADO','ADULTE']);
function categoryOf(run){const c=String(run.category||'').toUpperCase();return CATEGORIES.has(c)?c:'NON_CLASSEE'}
function compute(db,method='BEST'){
 if(!['BEST','SUM','AVERAGE'].includes(method))throw Error('Méthode de classement inconnue');
 const accepted=new Map();
 for(const r of db.runs||[]){
  if(r.status!=='ARRIVE_PROVISOIRE')continue;
  const result=review(db,r.id);
  const latest=(db.phase3?.reviews||[]).filter(x=>x.runId===r.id&&x.status==='REVUE_HUMAINE_SIMULATION').at(-1);
  const currentCorrections=result.correctionsApplied;
  if(!result.readyForHumanReview||!latest||latest.observedDurationMs!==result.observedDurationMs||JSON.stringify(latest.correctionsApplied||[])!==JSON.stringify(currentCorrections))continue;
  const category=categoryOf(r),key=category+'::'+String(r.number||r.vehicle||r.id);
  const item=accepted.get(key)||{category,number:r.number||null,vehicle:r.vehicle||null,times:[],runIds:[]};
  item.times.push(result.observedDurationMs);item.runIds.push(r.id);accepted.set(key,item);
 }
 const groups={ENFANT:[],ADO:[],ADULTE:[],NON_CLASSEE:[]};
 for(const item of accepted.values()){
  const total=item.times.reduce((a,b)=>a+b,0);
  const scoreMs=method==='BEST'?Math.min(...item.times):method==='SUM'?total:Math.round(total/item.times.length);
  groups[item.category].push({category:item.category,number:item.number,vehicle:item.vehicle,passages:item.times.length,scoreMs,runIds:item.runIds});
 }
 for(const list of Object.values(groups))list.sort((a,b)=>a.scoreMs-b.scoreMs||String(a.number).localeCompare(String(b.number))).forEach((x,i)=>x.rank=i+1);
 return {method,groups,official:false,realRaceApproved:false,reviewedRuns:[...accepted.values()].reduce((n,x)=>n+x.runIds.length,0),warning:'Classements provisoires de démonstration : validation officielle et tests terrain requis'};
}
module.exports={compute,categoryOf};
