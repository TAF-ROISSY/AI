'use strict';
/** Authenticated transport envelope for offline DRAFTS only. Not a trusted clock. */
const crypto=require('node:crypto');
const batch=require('./phase3-batch');
const STATIONS=new Set(['DEPART','ARRIVEE']);
function secret(value){if(typeof value!=='string'||Buffer.byteLength(value,'utf8')<32)throw Error('Clé de station insuffisante (32 octets minimum)');return value}
function payload(envelope){return JSON.stringify([envelope.version,envelope.station,envelope.batchId,envelope.createdAt,envelope.manifest]);}
function create(entries,station,batchId,createdAt,key){
 if(!STATIONS.has(station))throw Error('Station invalide');
 if(typeof batchId!=='string'||!/^[a-zA-Z0-9_-]{16,80}$/.test(batchId))throw Error('Identifiant de lot invalide');
 if(typeof createdAt!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(createdAt)||!Number.isFinite(Date.parse(createdAt)))throw Error('Date UTC invalide');
 const manifest=batch.manifest(entries);
 if(entries.some(x=>x.station!==station))throw Error('Lot de stations mélangées');
 const envelope={version:'NSR-SIGNED-DRAFT-V1',station,batchId,createdAt,manifest};
 return {...envelope,signature:crypto.createHmac('sha256',secret(key)).update(payload(envelope)).digest('hex')};
}
function verify(entries,envelope,key,seenIds){
 if(!envelope||envelope.version!=='NSR-SIGNED-DRAFT-V1'||!STATIONS.has(envelope.station)||typeof envelope.signature!=='string'||!/^[a-f0-9]{64}$/.test(envelope.signature))throw Error('Enveloppe invalide');
 // Rebuild the envelope from the original validated fields to enforce schema.
 const expected=create(entries,envelope.station,envelope.batchId,envelope.createdAt,key);
 const a=Buffer.from(envelope.signature,'hex'),b=Buffer.from(expected.signature,'hex');
 if(!crypto.timingSafeEqual(a,b))throw Error('Signature invalide');
 batch.verify(entries,envelope.manifest);
 if(seenIds&&seenIds.has(envelope.batchId))throw Error('Lot déjà reçu');
 return {authenticated:true,integrityVerified:true,batchId:envelope.batchId,station:envelope.station,count:expected.manifest.count,manualReviewRequired:true,trustedClock:false,official:false,departureAuthorized:false};
}
module.exports={create,verify};
