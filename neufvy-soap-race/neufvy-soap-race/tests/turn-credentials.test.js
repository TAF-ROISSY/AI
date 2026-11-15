const test=require('node:test');const assert=require('node:assert/strict');const crypto=require('node:crypto');const {issue}=require('../turn-credentials');
const config={url:'turns:radio.example.org:5349?transport=tcp',secret:'abcdefghijklmnopqrstuvwxyz1234567890'};
test('credentials match coturn shared secret algorithm',()=>{const x=issue(config,{name:'Agent 01',role:'checkpoint'},1700000000000);assert.equal(x.iceServers[0].username,'1700000600:Agent_01');assert.equal(x.iceServers[0].credential,crypto.createHmac('sha1',config.secret).update(x.iceServers[0].username).digest('base64'));});
test('does not expose TURN secret',()=>{const x=issue(config,{name:'Alice',role:'depart'});assert.ok(!JSON.stringify(x).includes(config.secret))});
test('rejects weak or missing secrets',()=>{assert.throws(()=>issue({...config,secret:'short'},{name:'A',role:'depart'}));assert.throws(()=>issue({...config,url:''},{name:'A',role:'depart'}))});
test('requires authenticated radio identity',()=>{assert.throws(()=>issue(config,null));assert.throws(()=>issue(config,{name:'A'}))});
test('bounds credential lifetime',()=>{assert.throws(()=>issue({...config,ttlSeconds:3601},{name:'A',role:'depart'}));assert.throws(()=>issue({...config,ttlSeconds:1},{name:'A',role:'depart'}))});
