'use strict';
// Secure-mode identity binding for manual station observations. Demo mode stays labelled and isolated.
function check(db,station,session){
  if(!session || !session.username || !session.role)throw Error('Session opérateur authentifiée obligatoire');
  if(!['DEPART','ARRIVEE'].includes(station))throw Error('Station inconnue');
  const expectedRole=station==='DEPART'?'depart':'arrivee';
  if(session.role!==expectedRole && session.role!=='direction')throw Error('Rôle incompatible avec la station');
  const configured=db.phase3?.stations?.[station];
  if(!configured)throw Error('Station non vérifiée');
  if(session.role!=='direction' && configured.operator.trim().toLowerCase()!==session.username.trim().toLowerCase())throw Error('Opérateur non affecté à cette station');
  return {station,username:session.username,role:session.role};
}
module.exports={check};
