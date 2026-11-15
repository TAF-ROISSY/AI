'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../public/revue-hors-ligne.html'),'utf8');
const server=fs.readFileSync(path.join(__dirname,'../server.js'),'utf8');
test('review page is allowlisted',()=>assert.match(server,/\'\/revue-hors-ligne\.html\'/));
test('review UI uses server-backed intake',()=>assert.match(html,/\/api\/phase3\/offline'/));
test('review UI requires human reason',()=>assert.match(html,/reason\.value\.trim\(\)\.length<5/));
test('review UI does not use unsafe HTML insertion',()=>assert.doesNotMatch(html,/innerHTML|document\.write|localStorage|sessionStorage/));
test('review UI never authorizes a start',()=>assert.doesNotMatch(html,/\/api\/action\/start|\/api\/phase3\/observe/));
