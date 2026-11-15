'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const phase2=require('../phase2'),core=require('../core');
function init(){const db=core.fresh();phase2.ensure(db);return db}
test('immutable identifiers and audit fields cannot be overwritten',()=>{const db=init();const x=phase2.create(db,'logistics',{label:'Barrières',location:'Départ',owner:'Équipe'},'organisation',core.audit);assert.throws(()=>phase2.update(db,'logistics',x.id,{id:'fake'},'organisation',core.audit),/protégé/);assert.throws(()=>phase2.update(db,'logistics',x.id,{history:[]},'organisation',core.audit),/protégé/);assert.equal(x.id!== 'fake',true)});
test('approved email content is immutable',()=>{const db=init();const x=phase2.create(db,'communications',{subject:'Infos',recipient:'test@example.org',message:'Départ'},'organisation',core.audit);phase2.update(db,'communications',x.id,{status:'VALIDE'},'organisation',core.audit);assert.throws(()=>phase2.update(db,'communications',x.id,{message:'changed'},'organisation',core.audit),/validé/)});
test('unknown phase 2 type is rejected',()=>assert.throws(()=>phase2.create(init(),'payments',{label:'x'},'direction',core.audit)));
test('invalid update payload is rejected',()=>{const db=init();const x=phase2.create(db,'logistics',{label:'Panneau',location:'Arrivée',owner:'Équipe'},'organisation',core.audit);assert.throws(()=>phase2.update(db,'logistics',x.id,null,'organisation',core.audit),/invalide/)});
