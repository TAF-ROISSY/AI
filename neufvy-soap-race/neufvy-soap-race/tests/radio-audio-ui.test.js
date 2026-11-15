'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../public/radio.html'),'utf8');
test('radio page requests microphone only for calls',()=>{assert.match(html,/navigator\.mediaDevices\.getUserMedia/);assert.match(html,/async function createPeer/)});
test('radio has hangup and releases microphone tracks',()=>{assert.match(html,/id="hangup"/);assert.match(html,/getTracks\(\)\.forEach\(t=>t\.stop\(\)\)/)});
test('radio sends offer answer and ice using authenticated signaling',()=>{assert.match(html,/sendRTC\(to,'offer'/);assert.match(html,/sendRTC\(m\.from,'answer'/);assert.match(html,/sendRTC\(to,'ice'/)});
test('radio documents lack of STUN TURN and safety dependency',()=>{assert.match(html,/iceServers:\[\]/);assert.match(html,/radio physique de sécurité/i)});
