'use strict';
/** Signed offline draft intake with durable replay journal. No official timing. */
const signed=require('./phase3-signed-exchange');
const imports=require('./phase3-import');
function ensure(db){imports.ensure(db);db.offlineIntake.receivedSignedBatches??=[];return db.offlineIntake}
function accept(db,request,actor,audit,keys){
 if(!['direction','securite'].includes(actor))throw Error('Habilitation insuffisante');
 const entries=request?.entries, envelope=request?.envelope;
 if(!Array.isArray(entries)||!envelope)throw Error('Lot signé requis');
 const station=envelope.station;
 const key=keys?.[station];
 if(typeof key!=='string'||Buffer.byteLength(key,'utf8')<32)throw Error('Clé station absente ou insuffisante');
 // Verify cryptographic signature and data BEFORE mutating the database.
 const journal=ensure(db);
 const seen=new Set(journal.receivedSignedBatches.map(x=>x.batchId));
 const verified=signed.verify(entries,envelope,key,seen);
 const result=imports.ingest(db,entries,actor,audit);
 journal.receivedSignedBatches.push({batchId:verified.batchId,station:verified.station,receivedAt:new Date().toISOString(),count:verified.count,added:result.added.length});
 if(typeof audit==='function')audit(db,actor,'PHASE3_SIGNED_BATCH_ACCEPTED',{batchId:verified.batchId,station:verified.station,count:verified.count});
 return {...verified,...result};
}
module.exports={ensure,accept};
