'use strict';
/** Read-only operational diagnostics. NEVER an authorization to run a real race. */
function inspect(db, options={}) {
  const blockers=[];
  if(db?.mode!=='DEMONSTRATION') blockers.push('Mode de démonstration non confirmé');
  if(db?.track?.state!=='OUVERTE') blockers.push('Piste fermée');
  if(db?.track?.clearConfirmed!==true) blockers.push('Libération physique de piste non confirmée');
  if(db?.criticalPostsCovered!==true) blockers.push('Couverture des postes critiques non confirmée');
  if(db?.timing?.syncVerified!==true) blockers.push('Synchronisation chronométrage non vérifiée');
  if(db?.timing?.backupVerified!==true) blockers.push('Chronométrage de secours non vérifié');
  if((db?.runs||[]).some(x=>['EN_PISTE','AUTORISE'].includes(x.status))) blockers.push('Passage en cours ou autorisation déjà émise');
  if((db?.incidents||[]).some(x=>x.status==='OUVERT'&&['MAJEUR','CRITIQUE'].includes(x.severity))) blockers.push('Incident majeur ou critique ouvert');
  if(options.secured!==true) blockers.push('Authentification applicative non activée');
  return {demoOnly:true,realRaceApproved:false,readyForSimulatedPreflight:blockers.length===0,blockers,checkedAt:new Date().toISOString()};
}
module.exports={inspect};
