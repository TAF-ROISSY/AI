'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {compute,categoryOf}=require('../phase3-standings');
function db(){return {runs:[],phase3:{stations:{DEPART:{},ARRIVEE:{}},observations:[],reviews:[]},track:{state:'OUVERTE'},incidents:[]}}
function add(d,id,number,category,start,end){d.runs.push({id,number,category,vehicle:'Caisse '+number,status:'ARRIVE_PROVISOIRE'});d.phase3.observations.push({id:id+'s',runId:id,station:'DEPART',observedAt:start},{id:id+'e',runId:id,station:'ARRIVEE',observedAt:end});d.phase3.reviews.push({runId:id,status:'REVUE_HUMAINE_SIMULATION',observedDurationMs:Date.parse(end)-Date.parse(start),correctionsApplied:[]})}
test('empty state stays provisional',()=>{const x=compute(db());assert.equal(x.official,false);assert.equal(x.reviewedRuns,0)});
test('separate rankings by category',()=>{const d=db();add(d,'1',5,'ENFANT','2026-01-01T10:00:00.000Z','2026-01-01T10:00:05.000Z');add(d,'2',3,'ADULTE','2026-01-01T10:00:00.000Z','2026-01-01T10:00:04.000Z');const x=compute(d);assert.equal(x.groups.ENFANT[0].rank,1);assert.equal(x.groups.ADULTE[0].rank,1)});
test('unreviewed timing is excluded',()=>{const d=db();add(d,'1',5,'ENFANT','2026-01-01T10:00:00.000Z','2026-01-01T10:00:05.000Z');d.phase3.reviews=[];assert.equal(compute(d).reviewedRuns,0)});
test('outdated review is excluded',()=>{const d=db();add(d,'1',5,'ADO','2026-01-01T10:00:00.000Z','2026-01-01T10:00:05.000Z');d.phase3.reviews[0].observedDurationMs=3000;assert.equal(compute(d).groups.ADO.length,0)});
test('reject unknown methods and category',()=>{assert.throws(()=>compute(db(),'FASTEST'));assert.equal(categoryOf({category:'unknown'}),'NON_CLASSEE')});
