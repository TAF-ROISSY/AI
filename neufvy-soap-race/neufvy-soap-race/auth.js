'use strict';
const crypto=require('node:crypto'),fs=require('node:fs');
const ROLES=['direction','securite','depart','arrivee','technique','benevoles','finances','organisation','checkpoint'];
const sessions=new Map(), attempts=new Map();
function hash(password,salt=crypto.randomBytes(16).toString('hex')){return {salt,hash:crypto.scryptSync(password,salt,64).toString('hex')}}
function verify(password,user){if(!user||!user.salt||!user.hash)return false;const actual=crypto.scryptSync(password,user.salt,64),expected=Buffer.from(user.hash,'hex');return actual.length===expected.length&&crypto.timingSafeEqual(actual,expected)}
function users(file){const data=JSON.parse(fs.readFileSync(file,'utf8'));if(!Array.isArray(data.users))throw Error('Fichier utilisateurs invalide');return data.users}
function login(file,username,password,ip='local'){const key=ip+':'+String(username).toLowerCase(),now=Date.now(),a=attempts.get(key)||{count:0,until:0};if(a.until>now)throw Error('Trop de tentatives. Réessayez plus tard');const u=users(file).find(x=>x.username===username&&x.enabled!==false);if(!verify(String(password),u)){a.count++;if(a.count>=5){a.until=now+15*60*1000;a.count=0}attempts.set(key,a);throw Error('Identifiants incorrects')}attempts.delete(key);if(!ROLES.includes(u.role))throw Error('Rôle utilisateur invalide');const token=crypto.randomBytes(32).toString('hex');sessions.set(crypto.createHash('sha256').update(token).digest('hex'),{username:u.username,role:u.role,expires:now+8*60*60*1000});return {token,role:u.role,username:u.username,expiresAt:new Date(now+8*60*60*1000).toISOString()}}
function session(token){if(typeof token!=='string'||token.length!==64)return null;const key=crypto.createHash('sha256').update(token).digest('hex'),s=sessions.get(key);if(!s)return null;if(s.expires<Date.now()){sessions.delete(key);return null}return s}
function logout(token){if(typeof token==='string')sessions.delete(crypto.createHash('sha256').update(token).digest('hex'))}
module.exports={hash,verify,login,session,logout,ROLES};
