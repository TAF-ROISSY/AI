'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const rtc=require('../radio-signaling'),group=require('../radio-group'),floor=require('../radio-floor');
const person=n=>({name:n,role:'depart'});
test.beforeEach(()=>{rtc.reset();group.reset();floor.reset()});
test('V44: explicit departure removes listener immediately',()=>{const a=person('A'),b=person('B');rtc.register(a,[],'v44_alice');rtc.register(b,[],'v44_bobbb');group.join(a,'v44_alice');group.join(b,'v44_bobbb');assert.equal(group.participants(a,'v44_alice').listeners.length,1);assert.deepEqual(group.leave(b,'v44_bobbb'),{left:true});assert.equal(group.participants(a,'v44_alice').listeners.length,0)});
test('V44: cannot leave another operator room',()=>{const a=person('A'),b=person('B');rtc.register(a,[],'v44_alice');rtc.register(b,[],'v44_bobbb');group.join(a,'v44_alice');assert.throws(()=>group.leave(b,'v44_alice'),/invalide/)});
test('V44: listener capacity enforced',()=>{for(let i=0;i<9;i++){const p=person('p'+i),id='v44_user_'+i;rtc.register(p,[],id);group.join(p,id)}const p=person('extra');rtc.register(p,[],'v44_extra_user');assert.throws(()=>group.join(p,'v44_extra_user'),/complet/)});
test('V44: leave invalidates collective signaling',()=>{const a=person('A'),b=person('B');rtc.register(a,[],'v44_alice');rtc.register(b,[],'v44_bobbb');group.join(a,'v44_alice');group.join(b,'v44_bobbb');floor.claim(a);group.leave(b,'v44_bobbb');assert.throws(()=>group.signal(a,{from:'v44_alice',to:'v44_bobbb',kind:'offer'}),/hors canal/)});
