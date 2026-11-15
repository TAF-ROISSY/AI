'use strict';
const {test}=require('node:test');const assert=require('node:assert/strict');
const {inspect}=require('../timing-diagnostics');
const t='2026-11-15T08:00:00.000Z',now=Date.parse('2026-11-15T10:00:00.000Z');
const station={commonTimebaseVerified:true,independentBackupVerified:true,verifiedAt:t};
function db(){return {runs:[{id:'R1',startAt:t}],phase3:{stations:{DEPART:station,ARRIVEE:station},observations:[]},hardwareTiming:{events:[]}}}
test('healthy snapshot is advisory only',()=>{const r=inspect(db(),now);assert.equal(r.status,'AUCUNE_ANOMALIE_DETECTEE');assert.equal(r.authorizesDeparture,false);assert.equal(r.certifiesTiming,false)});
test('missing backup fails diagnostics',()=>{const d=db();d.phase3.stations.ARRIVEE={...station,independentBackupVerified:false};assert.equal(inspect(d,now).issues[0].code,'STATION_NON_VERIFIEE')});
test('duplicate hardware event detected',()=>{const d=db();d.hardwareTiming.events=[{eventId:'x',station:'DEPART',observedAt:t},{eventId:'x',station:'DEPART',observedAt:t}];assert.ok(inspect(d,now).issues.some(x=>x.code==='EVENEMENT_DUPLIQUE'))});
test('intermediate before start detected',()=>{const d=db();d.runs[0].intermediateAt='2026-11-15T07:59:00.000Z';assert.deepEqual(inspect(d,now).runs[0].flags,['INTERMEDIAIRE_AVANT_DEPART'])});
test('intermediate after observed finish detected',()=>{const d=db();d.runs[0].intermediateAt='2026-11-15T08:03:00.000Z';d.phase3.observations=[{runId:'R1',station:'ARRIVEE',observedAt:'2026-11-15T08:02:00.000Z'}];assert.ok(inspect(d,now).runs[0].flags.includes('INTERMEDIAIRE_APRES_OBSERVATION_ARRIVEE'))});
test('diagnostics never mutate source',()=>{const d=db();const before=JSON.stringify(d);inspect(d,now);assert.equal(JSON.stringify(d),before)});
