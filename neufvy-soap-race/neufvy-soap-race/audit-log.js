'use strict';
// Journal d'audit en ajout seul (JSON Lines) avec chaînage SHA-256 : chaque ligne contient l'empreinte
// de la précédente. Une suppression, une insertion ou une modification rompt la chaîne et est détectée
// par verify(). Ce fichier complète db.audit (qui reste tronqué à 5000 entrées et réinscriptible).
// Limite : un attaquant ayant accès en écriture au disque peut réécrire tout le fichier ; une copie
// externe (sauvegarde immuable) reste nécessaire en production.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const GENESIS='0'.repeat(64);
function digest(prev,entry){return crypto.createHash('sha256').update(prev+'\n'+JSON.stringify(entry)).digest('hex')}
function lastHash(file){
 let text;try{text=fs.readFileSync(file,'utf8')}catch(e){if(e.code==='ENOENT')return {hash:GENESIS,seq:0};throw e}
 const lines=text.split('\n').filter(Boolean);if(!lines.length)return {hash:GENESIS,seq:0};
 const last=JSON.parse(lines[lines.length-1]);return {hash:last.hash,seq:last.seq};
}
function open(file){
 fs.mkdirSync(path.dirname(file),{recursive:true});
 let {hash,seq}=lastHash(file);
 return {file,append(entry){seq+=1;const line={seq,prev:hash,entry};line.hash=digest(hash,entry);fs.appendFileSync(file,JSON.stringify(line)+'\n',{mode:0o600});hash=line.hash;return line}};
}
function verify(file){
 let text;try{text=fs.readFileSync(file,'utf8')}catch(e){if(e.code==='ENOENT')return {ok:true,entries:0,head:GENESIS};throw e}
 let prev=GENESIS,seq=0;
 for(const raw of text.split('\n').filter(Boolean)){
  let line;try{line=JSON.parse(raw)}catch{return {ok:false,entries:seq,brokenAt:seq+1,reason:'Ligne illisible'}}
  seq+=1;
  if(line.seq!==seq||line.prev!==prev||line.hash!==digest(prev,line.entry))return {ok:false,entries:seq-1,brokenAt:seq,reason:'Chaînage rompu'};
  prev=line.hash;
 }
 return {ok:true,entries:seq,head:prev};
}
module.exports={open,verify,GENESIS};
