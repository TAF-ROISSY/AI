'use strict';const {test}=require('node:test');const assert=require('node:assert/strict');const {clockView,safeMediaUrl}=require('../live-reliability');
const snap={serverTime:'2026-11-15T09:00:10.000Z',trackSuspended:false,live:{status:'EN_PISTE',startAt:'2026-11-15T09:00:00.000Z'}};
test('live V40: chrono indicatif avance sur horloge de reception',()=>assert.equal(clockView(snap,1000,2500).elapsedMs,11500));
test('live V40: timeout masque chrono',()=>assert.equal(clockView(snap,1000,7001).state,'OFFLINE'));
test('live V40: suspension masque chrono',()=>assert.equal(clockView({...snap,trackSuspended:true},1000,2000).state,'SUSPENDED'));
test('live V40: depart futur invalide masque chrono',()=>assert.equal(clockView({...snap,live:{status:'EN_PISTE',startAt:'2026-11-15T09:01:00Z'}},1000,2000).state,'INVALID'));
test('live V40: données absentes ne lancent pas le chrono',()=>assert.equal(clockView({},1000,2000).state,'IDLE'));
test('live V40: URL javascript et http externe refusées',()=>{assert.equal(safeMediaUrl('javascript:alert(1)','https://race.example'),null);assert.equal(safeMediaUrl('http://other.example/video.mp4','https://race.example'),null)});
test('live V40: URL relative autorisée',()=>assert.equal(safeMediaUrl('/media/equipe.mp4','https://race.example'),'https://race.example/media/equipe.mp4'));
