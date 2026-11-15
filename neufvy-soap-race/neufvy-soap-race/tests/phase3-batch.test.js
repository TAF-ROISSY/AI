'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),batch=require('../phase3-batch');
const entry={station:'DEPART',runId:'RUN-001',operator:'Alice Martin',observedAt:'2026-11-14T12:00:00.000Z',status:'BROUILLON_HORS_LIGNE'};
test('manifeste déterministe pour un lot valide',()=>{const a=batch.manifest([entry]);assert.equal(a.count,1);assert.equal(a.sha256,batch.manifest([entry]).sha256)});
test('vérification explicite sans promotion officielle',()=>{const m=batch.manifest([entry]);const result=batch.verify([entry],m);assert.equal(result.valid,true);assert.equal(result.official,false);assert.equal(result.authenticated,false)});
test('altération de l’heure détectée',()=>{const m=batch.manifest([entry]);assert.throws(()=>batch.verify([{...entry,observedAt:'2026-11-14T12:00:01.000Z'}],m),/Intégrité/)});
test('nombre falsifié rejeté',()=>{const m=batch.manifest([entry]);assert.throws(()=>batch.verify([entry],{...m,count:2}),/Intégrité/)});
test('brouillon officiel interdit',()=>assert.throws(()=>batch.manifest([{...entry,official:true}]),/brouillons/));
test('manifeste malformé rejeté',()=>assert.throws(()=>batch.verify([entry],{schema:'BAD',count:1,sha256:'a'}),/Manifeste/));
