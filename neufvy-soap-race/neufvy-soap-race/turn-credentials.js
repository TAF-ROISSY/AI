"use strict";
const crypto=require('node:crypto');
// coturn REST credentials: temporary HMAC-SHA1 password, no long-lived secret sent to browser.
function issue(config,identity,now=Date.now()){
 const {url,secret,ttlSeconds=600}=config;
 if(!/^turns?:[^\s]+$/i.test(url||''))throw Error('TURN URL non configurée');
 if(typeof secret!=='string'||secret.length<32)throw Error('Secret TURN absent ou trop court');
 if(!identity||!identity.name||!identity.role)throw Error('Session radio invalide');
 if(!Number.isInteger(ttlSeconds)||ttlSeconds<60||ttlSeconds>3600)throw Error('TTL TURN invalide');
 const expiry=Math.floor(now/1000)+ttlSeconds;
 const user=String(identity.name).replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,50);
 const username=`${expiry}:${user}`;
 const credential=crypto.createHmac('sha1',secret).update(username).digest('base64');
 return {iceServers:[{urls:[url],username,credential}],expiresAt:new Date(expiry*1000).toISOString(),ttlSeconds};
}
module.exports={issue};
