'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),f=require('../radio-floor');
test.beforeEach(()=>f.reset());
test('a different role cannot steal a name-matched floor',()=>{f.claim({name:'Alex',role:'checkpoint'},'mairie',1000);assert.throws(()=>f.claim({name:'Alex',role:'depart'},null,1001),/occupé/)});
test('a different sector cannot renew a name-matched floor',()=>{f.claim({name:'Alex',role:'checkpoint'},'mairie',1000);assert.throws(()=>f.claim({name:'Alex',role:'checkpoint'},'eglise',1001),/occupé/)});
test('a different role cannot release floor of same name',()=>{f.claim({name:'Alex',role:'checkpoint'},'mairie',1000);assert.throws(()=>f.release({name:'Alex',role:'depart'},1001),/locuteur/)});
test('correct operator can renew same sector lease',()=>{f.claim({name:'Alex',role:'checkpoint'},'mairie',1000);assert.equal(f.claim({name:'Alex',role:'checkpoint'},'mairie',1001).busy,true)});
