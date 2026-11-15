'use strict';
// V45 : canal collectif en maillage persistant. Le dernier poste arrivé propose (offer) aux postes déjà
// présents ; la parole est arbitrée par radio-floor (un seul émetteur, bail lié au poste technique).
const test=require('node:test'),assert=require('node:assert/strict');
const rtc=require('../radio-signaling'),group=require('../radio-group'),floor=require('../radio-floor');
const vol={name:'Alice',role:'checkpoint'},pc={name:'Bob',role:'depart'},third={name:'Charles',role:'checkpoint'};
test.beforeEach(()=>{rtc.reset();group.reset();floor.reset();rtc.register(vol,['mairie'],'client_alice');rtc.register(pc,[],'client_bob');rtc.register(third,['virage'],'client_charles');group.join(vol,'client_alice');group.join(pc,'client_bob');group.join(third,'client_charles')});
test('listeners visible without personal information',()=>{const p=group.participants(vol,'client_alice');assert.equal(p.listeners.length,2);assert.deepEqual(Object.keys(p.listeners[0]),['id'])});
test('join returns the peers already present, without personal information',()=>{rtc.register({name:'Dora',role:'arrivee'},[],'client_dora1');const j=group.join({name:'Dora',role:'arrivee'},'client_dora1');assert.equal(j.peers.length,3);assert.deepEqual(Object.keys(j.peers[0]),['id'])});
test('only the latest joiner may offer (no glare)',()=>{assert.equal(group.signal(third,{from:'client_charles',to:'client_alice',kind:'offer',payload:{sdp:'x'}}).queued,true);assert.equal(rtc.poll(vol,'client_alice').inbox[0].kind,'group-offer');assert.throws(()=>group.signal(vol,{from:'client_alice',to:'client_charles',kind:'offer'}),/dernier poste/)});
test('only the earlier member may answer',()=>{assert.equal(group.signal(vol,{from:'client_alice',to:'client_bob',kind:'answer'}).queued,true);assert.throws(()=>group.signal(pc,{from:'client_bob',to:'client_alice',kind:'answer'}),/déjà présent/)});
test('links are negotiated without holding the floor',()=>{assert.equal(floor.state().busy,false);assert.equal(group.signal(pc,{from:'client_bob',to:'client_alice',kind:'ice',payload:{candidate:'c'}}).queued,true)});
test('cannot spoof client identity',()=>assert.throws(()=>group.signal(third,{from:'client_alice',to:'client_bob',kind:'offer'}),/invalide/));
test('non-member cannot signal into the channel',()=>{const x={name:'Eve',role:'depart'};rtc.register(x,[],'client_eve01');assert.throws(()=>group.signal(x,{from:'client_eve01',to:'client_alice',kind:'offer'}),/hors canal/)});
test('floor is bound to the speaking device and published as an opaque id',()=>{floor.claim(vol,'mairie',Date.now(),'client_alice');const seen=group.participants(third,'client_charles').floor;assert.equal(seen.speakerClientId,'client_alice');assert.equal(seen.by,'Autre poste');assert.equal(group.participants(pc,'client_bob').floor.by,'Alice')});
test('leaving the channel releases the floor held by that device',()=>{floor.claim(vol,'mairie',Date.now(),'client_alice');group.leave(vol,'client_alice');assert.equal(floor.state().busy,false)});
test('oversized signal rejected',()=>assert.throws(()=>group.signal(third,{from:'client_charles',to:'client_alice',kind:'offer',payload:{sdp:'x'.repeat(17000)}}),/volumineux/));
