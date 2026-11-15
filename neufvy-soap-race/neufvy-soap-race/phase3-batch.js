'use strict';
/** Integrity check for exported offline drafts; NOT authentication or trusted time. */
const crypto=require('node:crypto');
const intake=require('./phase3-import');
function canonical(entries){
 if(!Array.isArray(entries)||entries.length<1||entries.length>100)throw Error('Lot invalide (1 à 100)');
 return entries.map(intake.normalize);
}
function fingerprint(entries){return crypto.createHash('sha256').update(JSON.stringify(canonical(entries))).digest('hex')}
function manifest(entries){const normalized=canonical(entries);return {schema:'NSR-OFFLINE-V1',count:normalized.length,sha256:fingerprint(entries),official:false,departureAuthorized:false}}
function verify(entries,meta){
 if(!meta||meta.schema!=='NSR-OFFLINE-V1'||!Number.isInteger(meta.count)||typeof meta.sha256!=='string'||!/^[a-f0-9]{64}$/.test(meta.sha256))throw Error('Manifeste invalide');
 const actual=manifest(entries);
 const expected=Buffer.from(meta.sha256,'hex'),found=Buffer.from(actual.sha256,'hex');
 if(meta.count!==actual.count||!crypto.timingSafeEqual(expected,found))throw Error('Intégrité du lot non vérifiée');
 return {valid:true,count:actual.count,sha256:actual.sha256,manualReviewRequired:true,authenticated:false,trustedClock:false,official:false,departureAuthorized:false};
}
module.exports={canonical,fingerprint,manifest,verify};
