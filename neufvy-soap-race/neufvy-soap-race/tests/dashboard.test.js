'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {summary}=require('../dashboard');const core=require('../core');
test('tableau de bord vide et sûr',()=>{const d=summary(core.fresh());assert.equal(d.official,false);assert.equal(d.safety.readyForRealRace,false);assert.equal(Object.keys(d.modules).length,18)});
test('budget et exclusions des annulations',()=>{const db=core.fresh();db.phase2={finances:[{kind:'RECETTE',amountCents:2000,status:'PREVU'},{kind:'DEPENSE',amountCents:500,status:'PAYE'},{kind:'DEPENSE',amountCents:1000,status:'ANNULE'}]};const d=summary(db);assert.equal(d.finance.balanceCents,1500)});
test('incidents critiques ouverts identifiés',()=>{const db=core.fresh();db.incidents=[{status:'OUVERT',severity:'CRITIQUE'},{status:'RESOLU',severity:'CRITIQUE'}];assert.equal(summary(db).totals.criticalIncidents,1)});
test('autorisations en attente comptées',()=>{const db=core.fresh();db.phase2={permits:[{status:'OBTENU'},{status:'DEMANDE',dueDate:'2020-01-01'}]};const d=summary(db);assert.equal(d.totals.pendingPermits,1);assert.equal(d.totals.overduePermits,1)});
test('données manquantes gérées',()=>{const d=summary({});assert.equal(d.totals.runs,0);assert.equal(d.totals.registrations,0)});
