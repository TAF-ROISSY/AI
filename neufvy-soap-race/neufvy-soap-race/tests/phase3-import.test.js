'use strict';
const test=require('node:test'),assert=require('node:assert/strict');const m=require('../phase3-import');
const draft=()=>({station:'DEPART',runId:'run-123',operator:'agent A',observedAt:'2026-11-14T12:00:00.000Z',status:'BROUILLON_HORS_LIGNE',official:false,departureAuthorized:false});
test('import is draft only',()=>{const db={};const x=m.ingest(db,[draft()],'securite');assert.equal(x.added.length,1);assert.equal(x.official,false);assert.equal(x.departureAuthorized,false);assert.equal(db.offlineIntake.entries[0].status,'A_EXAMINER')});
test('duplicate import is idempotent',()=>{const db={};m.ingest(db,[draft()],'direction');const x=m.ingest(db,[draft()],'direction');assert.equal(x.added.length,0);assert.equal(x.duplicates.length,1)});
test('invalid batch is rejected before mutation',()=>{const db={};assert.throws(()=>m.ingest(db,[draft(),{...draft(),station:'X'}],'direction'),/Station/);assert.equal(db.offlineIntake,undefined)});
test('no operator can import official observations',()=>{assert.throws(()=>m.ingest({},[{...draft(),official:true}],'direction'),/non officiels/)});
test('review is independent and never creates official time',()=>{const db={};const id=m.ingest(db,[draft()],'securite').added[0].id;assert.throws(()=>m.decide(db,{id,decision:'REJETE',reason:'Erreur de saisie'},'securite'),/direction/);const x=m.decide(db,{id,decision:'REJETE',reason:'Erreur de saisie'},'direction');assert.equal(x.importedIntoTiming,false);assert.throws(()=>m.decide(db,{id,decision:'REJETE',reason:'Erreur de saisie'},'direction'),/déjà prise/)});
