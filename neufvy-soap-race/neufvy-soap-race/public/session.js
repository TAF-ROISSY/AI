'use strict';
/* Connexion par identifiant et mot de passe (mode sécurisé). Le jeton de session reste dans l'onglet
   (sessionStorage) : il n'est ni affiché, ni placé dans l'URL, ni partagé entre appareils. */
window.NsrSession={
 KEY:'nsr-session',
 read(){try{const s=JSON.parse(sessionStorage.getItem(this.KEY)||'null');return s&&typeof s.token==='string'&&Date.parse(s.expiresAt)>Date.now()?s:null}catch{return null}},
 async login(username,password){
  const res=await fetch('/api/auth/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:String(username).trim(),password}),cache:'no-store'});
  const data=await res.json().catch(()=>({}));
  if(!res.ok)throw Error(data.error||'Connexion refusée');
  const session={token:data.token,role:data.role,username:data.username,expiresAt:data.expiresAt};
  try{sessionStorage.setItem(this.KEY,JSON.stringify(session))}catch{}
  return session;
 },
 async logout(){const s=this.read();try{sessionStorage.removeItem(this.KEY)}catch{}if(s)await fetch('/api/auth/logout',{method:'POST',headers:{'x-session-token':s.token}}).catch(()=>{})}
};
