'use strict';
const phase2=require('./phase2');
const safeArray=x=>Array.isArray(x)?x:[];
function summary(db){
 phase2.ensure(db);
 const regs=safeArray(db.registrations),runs=safeArray(db.runs),incidents=safeArray(db.incidents);
 const openIncidents=incidents.filter(x=>x.status==='OUVERT');
 const blockers=openIncidents.filter(x=>['MAJEUR','CRITIQUE'].includes(x.severity));
 const finance=db.phase2.finances;
 const money=(kind)=>finance.filter(x=>x.kind===kind&&x.status!=='ANNULE').reduce((sum,x)=>sum+(Number.isSafeInteger(x.amountCents)?x.amountCents:0),0);
 const permits=db.phase2.permits;
 const now=new Date().toISOString().slice(0,10);
 const pendingPermits=permits.filter(x=>x.status!=='OBTENU');
 const overduePermits=pendingPermits.filter(x=>typeof x.dueDate==='string'&&x.dueDate<now);
 const track=db.track||{};
 return {
  generatedAt:new Date().toISOString(),mode:'DEMONSTRATION',official:false,
  totals:{registrations:regs.length,vehicles:db.phase2.vehicles.length,volunteers:db.phase2.volunteers.length,sponsors:db.phase2.sponsors.length,runs:runs.length,openIncidents:openIncidents.length,criticalIncidents:blockers.length,pendingPermits:pendingPermits.length,overduePermits:overduePermits.length},
  finance:{revenueCents:money('RECETTE'),expenseCents:money('DEPENSE'),balanceCents:money('RECETTE')-money('DEPENSE')},
  safety:{trackState:track.state||'INCONNU',trackClearConfirmed:track.clearConfirmed===true,criticalIncidents:blockers.length,realTimingValidated:false,readyForRealRace:false},
  modules:Object.fromEntries(Array.from({length:18},(_,i)=>'M'+String(i+1).padStart(2,'0')).map(k=>[k,safeArray(db.records?.[k]).length])),
  phase2:phase2.summary(db)
 };
}
module.exports={summary};
