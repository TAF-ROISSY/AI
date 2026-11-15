'use strict';
const {randomUUID}=require('node:crypto');
const MODULES=[
['M01','Compétition et catégories','🏆'],['M02','Inscriptions','📝'],['M03','Inspections techniques','🔧'],['M04','Chronométrage','⏱️'],['M05','Bénévoles','👥'],['M06','Sponsors','🤝'],['M07','Communication','📣'],['M08','Finances','💶'],['M09','Parcours et logistique','🗺️'],['M10','Réglementation','📋'],['M11','Public et animations','🎪'],['M12','Administration et sécurité','🔒'],['M13','Assistant IA','✨'],['M14','Équipes et véhicules','🏎️'],['M15','PC COURSE','📡'],['M16','Bilans et archives','📊'],['M17','Interfaces et accessibilité','📱'],['M18','Architecture et recette','🧪'] ];
const CATEGORIES={M01:'Catégorie',M02:'Inscription',M03:'Inspection',M04:'Passage',M05:'Affectation',M06:'Partenaire',M07:'Campagne',M08:'Mouvement',M09:'Équipement',M10:'Autorisation',M11:'Animation',M12:'Compte',M13:'Proposition IA',M14:'Véhicule',M15:'Incident',M16:'Bilan',M17:'Configuration',M18:'Scénario de recette'};
const DEFAULT_DATA={version:'V14.3-AUDIT',edition:'Édition de démonstration',mode:'DEMONSTRATION',track:{state:'FERMEE',clearConfirmed:false,clearBy:null,clearAt:null,stopReason:'Ouverture non validée'},timing:{startStation:'En attente',finishStation:'En attente',syncVerified:false,backupVerified:false},criticalPostsCovered:false,staffing:{posts:[],assignments:[]},records:{},runs:[],events:[],incidents:[],audit:[],ranking:{method:'BEST',official:false,approvedBy:null,approvedAt:null}};
function fresh(){const x=structuredClone(DEFAULT_DATA);for(const [id] of MODULES)x.records[id]=[];return x;}
// V45 : chaque entrée est aussi transmise à un puits optionnel (journal en ajout seul, audit-log.js).
let auditSink=null;function setAuditSink(fn){auditSink=typeof fn==='function'?fn:null}
function audit(db,actor,action,details){const entry={id:randomUUID(),at:new Date().toISOString(),actor,action,details};db.audit.unshift(entry);db.audit=db.audit.slice(0,5000);if(auditSink)auditSink(entry);}
function addRecord(db,module,data,actor){if(!CATEGORIES[module])throw Error('Module inconnu');const title=String(data.title||'').trim();if(!title)throw Error('Titre obligatoire');const r={id:randomUUID(),title:title.slice(0,160),status:String(data.status||'Brouillon').slice(0,60),description:String(data.description||'').slice(0,1500),owner:actor,createdAt:new Date().toISOString(),updatedAt:new Date().toISOString()};db.records[module].unshift(r);audit(db,actor,'CREATE_'+module,{id:r.id,title:r.title});return r;}
function updateRecord(db,module,id,patch,actor){const r=db.records[module]?.find(x=>x.id===id);if(!r)throw Error('Enregistrement introuvable');for(const k of ['title','status','description'])if(k in patch)r[k]=String(patch[k]).slice(0,k==='description'?1500:160);r.updatedAt=new Date().toISOString();audit(db,actor,'UPDATE_'+module,{id,patch});return r;}
function staffingStatus(db){
 const st=db.staffing||{posts:[],assignments:[]};
 const posts=st.posts.filter(p=>p.critical);
 return {posts:posts.map(p=>({id:p.id,name:p.name,required:p.required,covered:st.assignments.filter(a=>a.postId===p.id&&a.present===true&&a.qualified===true).length})),covered:posts.length>0&&posts.every(p=>st.assignments.filter(a=>a.postId===p.id&&a.present===true&&a.qualified===true).length>=p.required)};
}
function syncStaffing(db,actor){
 const status=staffingStatus(db);db.criticalPostsCovered=status.covered;
 if(!status.covered&&(db.track.state==='OUVERTE'||db.runs.some(r=>r.status==='AUTORISE')))stopTrack(db,actor,'Poste critique non couvert');
 return status;
}
function addPost(db,data,actor){
 db.staffing??={posts:[],assignments:[]};const name=String(data.name||'').trim();const required=Number(data.required);
 if(name.length<3||name.length>120||!Number.isInteger(required)||required<1||required>20)throw Error('Nom du poste ou effectif invalide');
 const post={id:randomUUID(),name,required,critical:true};db.staffing.posts.push(post);audit(db,actor,'STAFF_POST_CREATE',{id:post.id,name,required});syncStaffing(db,actor);return post;
}
function addAssignment(db,data,actor){
 db.staffing??={posts:[],assignments:[]};if(!db.staffing.posts.some(p=>p.id===data.postId))throw Error('Poste introuvable');
 const name=String(data.name||'').trim();if(name.length<2||name.length>120)throw Error('Nom du bénévole invalide');
 const assignment={id:randomUUID(),postId:data.postId,name,qualified:false,present:false};db.staffing.assignments.push(assignment);audit(db,actor,'STAFF_ASSIGN',{id:assignment.id,postId:data.postId});syncStaffing(db,actor);return assignment;
}
function updateAssignment(db,data,actor){
 const a=db.staffing?.assignments.find(x=>x.id===data.id);if(!a)throw Error('Affectation introuvable');
 if(typeof data.qualified!=='boolean'||typeof data.present!=='boolean')throw Error('Confirmation explicite requise');
 a.qualified=data.qualified;a.present=data.present;a.updatedAt=new Date().toISOString();audit(db,actor,'STAFF_VERIFY',{id:a.id,qualified:a.qualified,present:a.present});const status=syncStaffing(db,actor);return {assignment:a,status};
}
function startChecklist(db,vehicle){const missing=require('./checkpoints').gate(db);for(const [k,label] of [['registration','Inscription validée'],['documents','Documents validés'],['technical','Contrôle technique conforme'],['briefing','Briefing effectué'],['physical','Contrôle physique du passage'],['occupants','Occupants et EPI vérifiés'],['staff','Postes de sécurité confirmés']])if(vehicle[k]!==true)missing.push(label);if(!db.criticalPostsCovered)missing.push('Couverture des postes critiques');if(db.track.state!=='OUVERTE')missing.push('Piste non ouverte');if(!db.track.clearConfirmed)missing.push('Piste non déclarée physiquement libre');if(db.runs.some(x=>x.status==='EN_PISTE'))missing.push('Un véhicule est déjà sur la piste');if(!db.timing.syncVerified)missing.push('Synchronisation des stations non vérifiée');if(!db.timing.backupVerified)missing.push('Chronométrage de secours non vérifié');if((db.incidents||[]).some(i=>i.status==='OUVERT'&&['MAJEUR','CRITIQUE'].includes(i.severity)))missing.push('Incident majeur ou critique non résolu');return missing;}
function authorize(db,vehicle,actor){const missing=startChecklist(db,vehicle);if(missing.length)return {authorized:false,missing};if(db.runs.some(x=>x.status==='AUTORISE'))return {authorized:false,missing:['Une autorisation de départ est déjà en attente']};const id=randomUUID();const run={id,vehicle:vehicle.name||'Sans nom',number:vehicle.number||'—',checks:structuredClone(vehicle),authorizedBy:actor,authorizedAt:new Date().toISOString(),status:'AUTORISE',startAt:null,finishAt:null,elapsedMs:null};db.runs.unshift(run);db.track.clearConfirmed=false;audit(db,actor,'RUN_AUTHORIZED',{id,vehicle:run.vehicle});return {authorized:true,run};}
function start(db,id,actor){const r=db.runs.find(x=>x.id===id);if(!r||r.status!=='AUTORISE')throw Error('Autorisation absente ou déjà utilisée');if(db.runs.some(x=>x.status==='EN_PISTE'))throw Error('Une caisse est déjà sur la piste');if(!r.checks||Object.values(['registration','documents','technical','briefing','physical','occupants','staff'].map(k=>r.checks[k])).some(v=>v!==true))throw Error('Contrôles du passage incomplets');if(require('./checkpoints').gate(db).length)throw Error('Checkpoint rouge : départ interdit');if(db.track.state!=='OUVERTE'||!db.criticalPostsCovered||!db.timing.syncVerified||!db.timing.backupVerified||(db.incidents||[]).some(i=>i.status==='OUVERT'&&['MAJEUR','CRITIQUE'].includes(i.severity)))throw Error('Conditions critiques non satisfaites');r.status='EN_PISTE';r.startAt=new Date().toISOString();r.startBy=actor;db.track.clearConfirmed=false;audit(db,actor,'MANUAL_START',{id});return r;}
function finish(db,id,actor){const r=db.runs.find(x=>x.id===id);if(!r||r.status!=='EN_PISTE')throw Error('Passage non démarré');r.finishAt=new Date().toISOString();r.finishBy=actor;r.elapsedMs=new Date(r.finishAt)-new Date(r.startAt);r.status='ARRIVE_PROVISOIRE';db.ranking.official=false;db.ranking.approvedBy=null;db.ranking.approvedAt=null;db.track.clearConfirmed=false;audit(db,actor,'MANUAL_FINISH',{id,elapsedMs:r.elapsedMs});return r;}
function clearTrack(db,actor){if(db.runs.some(x=>x.status==='EN_PISTE'))throw Error('Véhicule encore sur piste');if(db.track.state!=='OUVERTE')throw Error('Piste fermée');db.track.clearConfirmed=true;db.track.clearBy=actor;db.track.clearAt=new Date().toISOString();audit(db,actor,'PHYSICAL_TRACK_CLEAR',{});}
function stopTrack(db,actor,reason){db.track.state='FERMEE';db.track.clearConfirmed=false;db.track.stopReason=reason||'Arrêt de sécurité';for(const r of db.runs)if(r.status==='AUTORISE')r.status='AUTORISATION_ANNULEE';audit(db,actor,'TRACK_STOP',{reason});}


function createIncident(db,data,actor){
 const severity=String(data.severity||'');
 if(!['INFO','MINEUR','MAJEUR','CRITIQUE'].includes(severity))throw Error('Gravité invalide');
 const description=String(data.description||'').trim();
 if(description.length<10||description.length>1500)throw Error('Description détaillée obligatoire (10 à 1500 caractères)');
 db.incidents??=[];
 const item={id:randomUUID(),severity,description,status:'OUVERT',createdAt:new Date().toISOString(),createdBy:actor,history:[]};
 db.incidents.unshift(item);audit(db,actor,'INCIDENT_CREATED',{id:item.id,severity});
 if(['MAJEUR','CRITIQUE'].includes(severity))stopTrack(db,actor,'Incident '+severity+' : '+item.id);
 return item;
}
function resolveIncident(db,data,actor){
 const item=(db.incidents||[]).find(x=>x.id===data.id);
 if(!item)throw Error('Incident introuvable');
 if(item.status!=='OUVERT')throw Error('Incident déjà clôturé');
 const reason=String(data.reason||'').trim();
 if(reason.length<10)throw Error('Compte rendu de résolution obligatoire');
 item.status='RESOLU';item.resolvedAt=new Date().toISOString();item.resolvedBy=actor;
 item.history.push({at:item.resolvedAt,actor,reason});
 audit(db,actor,'INCIDENT_RESOLVED',{id:item.id,reason});
 // La résolution ne rouvre jamais automatiquement la piste.
 return item;
}

function setRankingMethod(db,method,actor){
 if(!['BEST','SUM','AVERAGE'].includes(method))throw Error('Méthode de classement inconnue');
 if(db.ranking.official)throw Error('Classement officiel verrouillé');
 db.ranking.method=method;audit(db,actor,'RANKING_METHOD',{method});return db.ranking;
}
function correctRun(db,id,patch,actor){
 const r=db.runs.find(x=>x.id===id);if(!r)throw Error('Passage introuvable');
 if(db.ranking.official)throw Error('Classement officiel verrouillé');
 if(!['ARRIVE_PROVISOIRE','DNF','DSQ'].includes(r.status))throw Error('Passage non modifiable');
 const reason=String(patch.reason||'').trim();if(reason.length<8)throw Error('Motif détaillé obligatoire');
 const status=patch.status||r.status;if(!['ARRIVE_PROVISOIRE','DNF','DSQ'].includes(status))throw Error('Statut incorrect');
 const elapsedMs=status==='ARRIVE_PROVISOIRE'?Number(patch.elapsedMs):null;
 if(status==='ARRIVE_PROVISOIRE'&&(!Number.isInteger(elapsedMs)||elapsedMs<1||elapsedMs>86400000))throw Error('Temps corrigé invalide');
 const before={status:r.status,elapsedMs:r.elapsedMs};r.corrections??=[];r.corrections.push({id:randomUUID(),at:new Date().toISOString(),actor,reason,before,after:{status,elapsedMs}});
 r.status=status;r.elapsedMs=elapsedMs;audit(db,actor,'RUN_CORRECTION',{id,reason,before,after:{status,elapsedMs}});return r;
}
function standings(db){
 const method=db.ranking?.method||'BEST',groups=new Map();
 for(const r of db.runs){if(r.status!=='ARRIVE_PROVISOIRE'||!Number.isFinite(r.elapsedMs)||r.elapsedMs<=0)continue;
 const key=String(r.number)+'::'+String(r.vehicle);const g=groups.get(key)||{number:r.number,vehicle:r.vehicle,times:[]};g.times.push(r.elapsedMs);groups.set(key,g)}
 return [...groups.values()].map(g=>({...g,passages:g.times.length,scoreMs:method==='BEST'?Math.min(...g.times):method==='SUM'?g.times.reduce((a,b)=>a+b,0):Math.round(g.times.reduce((a,b)=>a+b,0)/g.times.length)})).sort((a,b)=>a.scoreMs-b.scoreMs||String(a.number).localeCompare(String(b.number))).map((g,i)=>({rank:i+1,number:g.number,vehicle:g.vehicle,passages:g.passages,scoreMs:g.scoreMs}));
}
function approveRanking(db,actor){if(db.runs.some(x=>['AUTORISE','EN_PISTE'].includes(x.status)))throw Error('Passages en attente ou en piste');if(db.runs.some(x=>x.status==='ARRIVE_PROVISOIRE'&&!Number.isInteger(x.elapsedMs)))throw Error('Temps incomplets');db.ranking.official=true;db.ranking.approvedBy=actor;db.ranking.approvedAt=new Date().toISOString();audit(db,actor,'RANKING_OFFICIAL',{method:db.ranking.method,count:standings(db).length});return db.ranking;}

module.exports={setAuditSink,createIncident,resolveIncident,staffingStatus,syncStaffing,addPost,addAssignment,updateAssignment,MODULES,CATEGORIES,fresh,audit,addRecord,updateRecord,startChecklist,authorize,start,finish,clearTrack,stopTrack,setRankingMethod,correctRun,standings,approveRanking};
