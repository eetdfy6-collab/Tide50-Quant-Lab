import page from './dashboard.html';
import {RUN} from './engine.mjs';
const headers={'Cache-Control':'private,no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','X-Robots-Tag':'noindex,nofollow,noarchive','Cross-Origin-Resource-Policy':'same-origin'};
const cookie='__Host-tide15';
const set=v=>({'Set-Cookie':cookie+'='+v+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+(v?16*86400:0)});
const reply=(s,code=200,h={})=>new Response(s,{status:code,headers:{...headers,...h}});
export async function mobile(req,env,obj,verify){
 const {origin,pathname}=new URL(req.url),method=req.method;
 if((pathname==='/m'||pathname==='/m/')&&method==='GET'){
  const nonce=crypto.randomUUID().replaceAll('-','');
  return reply(page.replaceAll('NONCE_HERE',nonce),200,{'Content-Type':'text/html; charset=UTF-8',
   'Content-Security-Policy':"default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
 }
 const valid=async code=>/^[A-Z2-7]{24}$/.test(code||'')&&await verify(code,env.VIEW_HASH);
 if(method==='POST'&&req.headers.get('Origin')===origin&&req.headers.get('X-Paper')==='1'){
  if(pathname==='/m/logout')return reply(null,204,set(''));
  if(pathname==='/m/login'){
   const code=req.headers.get('X-Viewer');
   return await valid(code)?reply(null,204,set(code)):reply(null,401);
  }
 }
 if(pathname!=='/m/data'||method!=='GET')return reply(null,404);
 const v=req.headers.get('Cookie')?.split(';').map(x=>x.trim()).find(x=>x.startsWith(cookie+'='))?.slice(cookie.length+1);
 if(!await valid(v))return reply(null,401);
 const r=await obj().fetch('https://internal/snapshot');
 const {state:d,next,now}=await r.json();
 if(d?.version!==RUN||d.mode!=='paper')return reply(null,503);
 return reply(JSON.stringify({...d,ledger:d.ledger.slice(-30).reverse(),events:d.events.slice(0,8),now,next,settlements:undefined}),200,{'Content-Type':'application/json; charset=utf-8'});
}
