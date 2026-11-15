'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const signed=require('../phase3-signed-exchange'),secure=require('../phase3-secure-intake');
const key='a'.repeat(48),other='b'.repeat(48);
const entries=[{station:'DEPART',runId:'RUN-001',operator:'Operateur A',observedAt:'2026-11-14T12:00:00.000Z',status:'BROUILLON_HORS_LIGNE'}];
function request(id='batch_1234567890123456'){return {entries:structuredClone(entries),envelope:signed.create(entries,'DEPART',id,'2026-11-14T12:05:00.000Z',key)}}
test('lot signé intégré en brouillon non officiel',()=>{const db={};const x=secure.accept(db,request(),'direction',null,{DEPART:key});assert.equal(x.authenticated,true);assert.equal(x.official,false);assert.equal(db.offlineIntake.entries[0].status,'A_EXAMINER');assert.equal(db.offlineIntake.receivedSignedBatches.length,1)});
test('rejeu rejeté même après sérialisation/rechargement',()=>{const db={};secure.accept(db,request(),'direction',null,{DEPART:key});const loaded=JSON.parse(JSON.stringify(db));assert.throws(()=>secure.accept(loaded,request(),'direction',null,{DEPART:key}),/déjà reçu/);assert.equal(loaded.offlineIntake.entries.length,1)});
test('signature invalide ne modifie pas le journal',()=>{const db={};assert.throws(()=>secure.accept(db,request(),'direction',null,{DEPART:other}),/Signature invalide/);assert.equal(db.offlineIntake?.entries?.length||0,0)});
test('observation modifiée rejetée',()=>{const db={};const b=request();b.entries[0].observedAt='2026-11-14T12:01:00.000Z';assert.throws(()=>secure.accept(db,b,'direction',null,{DEPART:key}));assert.equal(db.offlineIntake?.receivedSignedBatches?.length||0,0)});
test('station et habilitation contrôlées',()=>{assert.throws(()=>secure.accept({},request(),'organisation',null,{DEPART:key}),/Habilitation/);assert.throws(()=>secure.accept({},request(),'direction',null,{ARRIVEE:key}),/Clé station/)});
test('lot distinct conserve les doublons d’observations à examiner',()=>{const db={};secure.accept(db,request(),'direction',null,{DEPART:key});const x=secure.accept(db,request('batch_9999999999999999'),'direction',null,{DEPART:key});assert.equal(x.added.length,0);assert.equal(x.duplicates.length,1);assert.equal(db.offlineIntake.receivedSignedBatches.length,2)});
