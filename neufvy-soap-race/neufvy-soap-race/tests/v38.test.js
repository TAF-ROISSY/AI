'use strict';
const {test}=require('node:test');const assert=require('node:assert/strict');const crypto=require('node:crypto');
const h=require('../legacy/hardware-timing');const live=require('../live-show');
const secret='a'.repeat(40);
function db(){return {runs:[{id:'run-1',status:'EN_PISTE',startAt:'2026-11-15T10:00:00.000Z',number:'7',vehicle:'Bolide'}],track:{state:'OUVERTE'},ranking:{official:false,method:'BEST'},audit:[]}}
function signed(station='INTERMEDIAIRE',eventId='event-1234',observedAt='2026-11-15T10:00:20.000Z'){const p={station,runId:'run-1',eventId,observedAt};p.signature=crypto.createHmac('sha256',secret).update([station,p.runId,eventId,observedAt].join('\n')).digest('hex');return p}
const audit=()=>{};
test('hardware requires secret',()=>assert.throws(()=>h.ingest(db(),signed(),'',audit)));
test('hardware rejects tampering',()=>{const p=signed();p.runId='other';assert.throws(()=>h.ingest(db(),p,secret,audit),/Signature/)});
test('hardware rejects non-track state',()=>{const d=db();d.runs[0].status='AUTORISE';assert.throws(()=>h.ingest(d,signed(),secret,audit))});
test('hardware rejects future timestamp',()=>{const p=signed('INTERMEDIAIRE','event-1234',new Date(Date.now()+60000).toISOString());assert.throws(()=>h.ingest(db(),p,secret,audit),/fenêtre/)});
test('hardware rejects replay',()=>{const d=db();d.runs[0].startAt=new Date(Date.now()-30000).toISOString();const p=signed('INTERMEDIAIRE','event-1234',new Date(Date.now()-10000).toISOString());h.ingest(d,p,secret,audit);assert.throws(()=>h.ingest(d,p,secret,audit))});
test('hardware split stored without auto start',()=>{const d=db();d.runs[0].startAt=new Date(Date.now()-30000).toISOString();const p=signed('INTERMEDIAIRE','event-1234',new Date(Date.now()-10000).toISOString());const r=h.ingest(d,p,secret,audit);assert.equal(r.automaticStart,false);assert.equal(d.runs[0].intermediateSource,'CAPTEUR_SIGNE')});
test('public podium only official',()=>{const d=db();assert.deepEqual(live.publicState(d).podium,[]);d.ranking.official=true;assert.ok(Array.isArray(live.publicState(d).podium))});
