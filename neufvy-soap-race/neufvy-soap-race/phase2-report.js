'use strict';
const {TYPES,ensure}=require('./phase2');
function report(db){
 ensure(db);
 const totals={revenueCents:0,expenseCents:0,balanceCents:0};
 for(const row of db.phase2.finances){
  if(row.status==='ANNULE')continue;
  if(row.kind==='RECETTE')totals.revenueCents+=row.amountCents;
  if(row.kind==='DEPENSE')totals.expenseCents+=row.amountCents;
 }
 totals.balanceCents=totals.revenueCents-totals.expenseCents;
 const permits=db.phase2.permits.filter(p=>p.status!=='OBTENU').map(p=>({id:p.id,label:p.label,status:p.status,dueDate:p.dueDate}));
 const volunteers=db.phase2.volunteers.filter(p=>p.status!=='CONFIRME').map(p=>({id:p.id,post:p.post,status:p.status}));
 const vehicles=db.phase2.vehicles.filter(p=>p.status!=='CONFORME').map(p=>({id:p.id,number:p.number,status:p.status}));
 const communications=db.phase2.communications.filter(p=>p.status==='VALIDE').map(p=>({id:p.id,subject:p.subject,status:p.status}));
 return {demoOnly:true,generatedAt:new Date().toISOString(),counts:Object.fromEntries(Object.keys(TYPES).map(t=>[t,db.phase2[t].length])),totals,alerts:{permits,volunteers,vehicles,communications}};
}
function csvCell(value){const s=String(value??'');return '"'+s.replace(/"/g,'""')+'"'}
function csv(db,type){ensure(db);if(!TYPES[type])throw Error('Type Phase 2 inconnu');const fields={vehicles:['id','registrationId','name','number','status'],volunteers:['id','name','post','shift','status'],sponsors:['id','name','contact','contribution','status'],finances:['id','label','kind','amountCents','status'],logistics:['id','label','location','owner','status'],permits:['id','label','authority','dueDate','status'],communications:['id','subject','recipient','status','sentAt']}[type];return '\uFEFF'+[fields.map(csvCell).join(';'),...db.phase2[type].map(row=>fields.map(f=>csvCell(row[f])).join(';'))].join('\r\n')+'\r\n'}
module.exports={report,csv};
