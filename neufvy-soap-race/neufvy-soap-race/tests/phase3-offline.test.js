'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {draft,reviewQueue}=require('../phase3-offline');
const valid=()=>({station:'DEPART',runId:'RUN-001',observedAt:'2026-11-14T12:00:00.000Z',operator:'Alice'});
test('creates explicitly unofficial draft',()=>{const d=draft(valid());assert.equal(d.status,'BROUILLON_HORS_LIGNE');assert.equal(d.official,false);assert.equal(d.departureAuthorized,false)});
test('rejects unknown station',()=>assert.throws(()=>draft({...valid(),station:'PC'}),/Station/));
test('rejects invalid timestamps',()=>assert.throws(()=>draft({...valid(),observedAt:'now'}),/Horodatage/));
test('rejects missing operator',()=>assert.throws(()=>draft({...valid(),operator:''}),/Opérateur/));
test('offline queue never auto-replays',()=>{const s=reviewQueue([draft(valid())]);assert.equal(s.automaticReplayAllowed,false);assert.equal(s.manualReconciliationRequired,true);assert.equal(s.departureAuthorized,false)});
