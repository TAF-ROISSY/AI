'use strict';const test=require('node:test'),assert=require('node:assert/strict');const f=require('../radio-floor');const a={name:'Alice',role:'checkpoint'},b={name:'Bob',role:'depart'};test.beforeEach(()=>f.reset());
test('can claim channel',()=>{assert.equal(f.claim(a,'mairie',1000).busy,true)});
test('blocks competing speaker',()=>{f.claim(a,'mairie',1000);assert.throws(()=>f.claim(b,null,2000),/occupé/)});
test('lease expires fail closed',()=>{f.claim(a,'mairie',1000);assert.equal(f.state(13001).busy,false)});
test('only owner can release',()=>{f.claim(a,'mairie');assert.throws(()=>f.release(b),/locuteur/);assert.equal(f.release(a).busy,false)});
test('unauthorized roles denied',()=>{assert.throws(()=>f.claim({name:'X',role:'spectateur'}),/autorisé/)});
test('owner can renew',()=>{f.claim(a,'mairie',1000);assert.equal(f.claim(a,'mairie',2000).busy,true)});
