'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
test('server binds loopback only',()=>{const s=fs.readFileSync(path.join(__dirname,'..','server.js'),'utf8');assert.match(s,/server\.listen\(PORT,'127\.0\.0\.1'/)});
test('demo mode is explicitly labelled',()=>{const s=fs.readFileSync(path.join(__dirname,'..','public','manifest.json'),'utf8');assert.match(s,/Démonstration/)});
test('course operations require human prestart checks',()=>{const s=fs.readFileSync(path.join(__dirname,'..','core.js'),'utf8');assert.match(s,/startChecklist/)});
