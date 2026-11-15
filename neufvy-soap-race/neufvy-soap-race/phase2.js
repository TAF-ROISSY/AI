'use strict';
const {randomUUID}=require('node:crypto');
const TYPES={
 vehicles:{roles:['direction','organisation','technique'],required:['registrationId','name','number'],status:['EN_ATTENTE','CONTROLE','CONFORME','NON_CONFORME']},
 volunteers:{roles:['direction','organisation','benevoles'],required:['name','post','shift'],status:['INSCRIT','A_CONFIRMER','CONFIRME','ABSENT']},
 sponsors:{roles:['direction','organisation','finances'],required:['name','contact','contribution'],status:['PROSPECT','CONTACTE','ACCORD','FACTURE','PAYE']},
 finances:{roles:['direction','finances'],required:['label','kind','amountCents'],status:['PREVU','ENGAGE','PAYE','ANNULE']},
 logistics:{roles:['direction','organisation'],required:['label','location','owner'],status:['A_FAIRE','EN_COURS','TERMINE','BLOQUE']},
 permits:{roles:['direction','organisation'],required:['label','authority','dueDate'],status:['A_DEMANDER','DEMANDE','OBTENU','REFUSE','EXPIRE']},
 communications:{roles:['direction','organisation'],required:['subject','recipient','message'],status:['BROUILLON','VALIDE','ENVOYE_MANUELLEMENT']}
};
const now=()=>new Date().toISOString();
function ensure(db){if(!db.phase2||typeof db.phase2!=='object')db.phase2={};for(const k of Object.keys(TYPES))if(!Array.isArray(db.phase2[k]))db.phase2[k]=[];}
function validate(type,p){const schema=TYPES[type];if(!schema)throw Error('Type Phase 2 inconnu');if(!p||typeof p!=='object'||Array.isArray(p))throw Error('Données invalides');for(const k of schema.required){const v=p[k];if(v===undefined||v===null||String(v).trim()==='')throw Error('Champ obligatoire : '+k)}
 if(type==='finances'){if(!['RECETTE','DEPENSE'].includes(p.kind))throw Error('Nature financière invalide');if(!Number.isSafeInteger(p.amountCents)||p.amountCents<0)throw Error('Montant en centimes invalide')}
 if(type==='sponsors'&&(!Number.isSafeInteger(p.contribution)||p.contribution<0))throw Error('Contribution en centimes invalide');
 if(type==='communications'){if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(p.recipient)))throw Error('Destinataire e-mail invalide');if(p.channel&&p.channel!=='EMAIL')throw Error('Communications externes par e-mail uniquement')}
 if(type==='permits'&&!/^\d{4}-\d{2}-\d{2}$/.test(p.dueDate))throw Error('Date attendue AAAA-MM-JJ');
 if(type==='vehicles'&&!String(p.registrationId).trim())throw Error('Inscription requise');
 if(p.status&&!schema.status.includes(p.status))throw Error('Statut invalide');
}
function create(db,type,p,actor,audit){ensure(db);const schema=TYPES[type];if(!schema)throw Error('Type inconnu');if(!schema.roles.includes(actor))throw Error('Habilitation insuffisante');validate(type,p);
 if(type==='vehicles'&&!db.registrations?.some(x=>x.id===p.registrationId))throw Error('Inscription associée introuvable');
 const item={id:randomUUID(),...Object.fromEntries(Object.entries(p).filter(([k,v])=>!['id','history','createdAt','updatedAt'].includes(k)&&['string','number','boolean'].includes(typeof v))),status:p.status||schema.status[0],createdAt:now(),updatedAt:now(),history:[{at:now(),actor,action:'CREATE'}]};if(type==='communications'){item.channel='EMAIL';item.status='BROUILLON';item.sentAt=null}db.phase2[type].unshift(item);audit(db,actor,'PHASE2_CREATE',{type,id:item.id});return item}
function update(db,type,id,p,actor,audit){ensure(db);const schema=TYPES[type];if(!schema)throw Error('Type inconnu');if(!schema.roles.includes(actor))throw Error('Habilitation insuffisante');const item=db.phase2[type].find(x=>x.id===id);if(!item)throw Error('Fiche introuvable');if(type==='communications'&&item.status==='ENVOYE_MANUELLEMENT')throw Error('Message archivé non modifiable');if(!p||typeof p!=='object'||Array.isArray(p))throw Error('Modification invalide');if(Object.keys(p).some(k=>['id','history','createdAt','updatedAt','sentAt','channel'].includes(k)))throw Error('Champ protégé');const merged={...item,...p};validate(type,merged);if(type==='communications'&&p.channel&&p.channel!=='EMAIL')throw Error('E-mail uniquement');if(type==='communications'&&p.status==='ENVOYE_MANUELLEMENT'&&item.status!=='VALIDE')throw Error('Validation humaine préalable obligatoire');if(type==='communications'&&p.status==='VALIDE'&&item.status!=='BROUILLON')throw Error('Transition interdite');if(type==='communications'&&item.status==='VALIDE'&&Object.keys(p).some(k=>k!=='status'))throw Error('Message validé non modifiable');if(type==='vehicles'&&p.registrationId&&!db.registrations?.some(x=>x.id===p.registrationId))throw Error('Inscription introuvable');const editable=Object.fromEntries(Object.entries(p).filter(([k,v])=>!['id','history','createdAt','updatedAt','sentAt'].includes(k)&&['string','number','boolean'].includes(typeof v)));Object.assign(item,editable);item.updatedAt=now();if(type==='communications'&&item.status==='ENVOYE_MANUELLEMENT')item.sentAt=now();item.history.push({at:now(),actor,action:'UPDATE',fields:Object.keys(editable)});audit(db,actor,'PHASE2_UPDATE',{type,id});return item}
function summary(db){ensure(db);return Object.fromEntries(Object.keys(TYPES).map(k=>[k,{count:db.phase2[k].length,byStatus:Object.fromEntries(TYPES[k].status.map(s=>[s,db.phase2[k].filter(x=>x.status===s).length]))}]))}
module.exports={TYPES,ensure,create,update,summary};
