'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {inspect}=require('../readiness'),{fresh}=require('../core');
test('fail closed on a fresh instance',()=>{const x=inspect(fresh());assert.equal(x.readyForSimulatedPreflight,false);assert.equal(x.realRaceApproved,false);assert.ok(x.blockers.length>0)});
test('security mode is mandatory for simulated readiness',()=>{const d=fresh();d.track.state='OUVERTE';d.track.clearConfirmed=true;d.criticalPostsCovered=true;d.timing.syncVerified=true;d.timing.backupVerified=true;assert.equal(inspect(d).readyForSimulatedPreflight,false);assert.equal(inspect(d,{secured:true}).readyForSimulatedPreflight,true)});
test('active run blocks a new preflight',()=>{const d=fresh();d.track.state='OUVERTE';d.track.clearConfirmed=true;d.criticalPostsCovered=true;d.timing.syncVerified=true;d.timing.backupVerified=true;d.runs.push({status:'AUTORISE'});assert.match(inspect(d,{secured:true}).blockers.join(' '),/autorisation/)});
test('critical incident blocks readiness',()=>{const d=fresh();d.incidents=[{status:'OUVERT',severity:'CRITIQUE'}];assert.match(inspect(d,{secured:true}).blockers.join(' '),/Incident/)});
test('never represents approval for a real race',()=>{const d=fresh();assert.equal(inspect(d,{secured:true}).realRaceApproved,false);assert.equal(inspect(d,{secured:true}).demoOnly,true)});
