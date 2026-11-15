'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {report,csv}=require('../phase2-report');
const make=()=>({phase2:{finances:[{kind:'RECETTE',amountCents:2000,status:'PAYE'},{kind:'DEPENSE',amountCents:750,status:'PAYE'},{kind:'DEPENSE',amountCents:500,status:'ANNULE'}],permits:[{id:'p',label:'Préfecture',status:'DEMANDE',dueDate:'2027-05-01'}],volunteers:[],vehicles:[],communications:[]}});
test('finance totals exclude cancelled entries',()=>{const r=report(make());assert.deepEqual(r.totals,{revenueCents:2000,expenseCents:750,balanceCents:1250})});
test('permits awaiting approval are flagged',()=>assert.equal(report(make()).alerts.permits.length,1));
test('report is explicitly demonstration only',()=>assert.equal(report(make()).demoOnly,true));
test('CSV escapes spreadsheet separators and quotes',()=>{const d=make();d.phase2.sponsors=[{id:'1',name:'A;"B"',contact:'x',contribution:100,status:'PROSPECT'}];assert.match(csv(d,'sponsors'),/"A;""B"""/)});
test('CSV rejects unknown registry',()=>assert.throws(()=>csv(make(),'nonsense'),/inconnu/));
