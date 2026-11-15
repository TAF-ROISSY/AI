'use strict';
const test=require('node:test');const assert=require('node:assert/strict');const {check}=require('../phase3-operator');
const db={phase3:{stations:{DEPART:{operator:'Alice'},ARRIVEE:{operator:'Bob'}}}};
test('authenticated assigned departure operator is accepted',()=>assert.equal(check(db,'DEPART',{username:'alice',role:'depart'}).username,'alice'));
test('other operator cannot record on station',()=>assert.throws(()=>check(db,'DEPART',{username:'Bob',role:'depart'}),/non affecté/));
test('arrival role cannot record departure',()=>assert.throws(()=>check(db,'DEPART',{username:'Alice',role:'arrivee'}),/incompatible/));
test('missing authentication fails closed',()=>assert.throws(()=>check(db,'DEPART',null),/authentifiée/));
test('direction may review either verified station',()=>assert.equal(check(db,'ARRIVEE',{username:'Director',role:'direction'}).station,'ARRIVEE'));
test('unverified station cannot be used',()=>assert.throws(()=>check({phase3:{stations:{}}},'DEPART',{username:'Alice',role:'depart'}),/non vérifiée/));
