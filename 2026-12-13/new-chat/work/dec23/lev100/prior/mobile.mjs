import {GRID_RUN} from './grid.mjs';
import page from './mobile.html';
import {RUN} from './rules.mjs';
const base={'Cache-Control':'private, no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','X-Robots-Tag':'noindex, nofollow, noarchive','Cross-Origin-Resource-Policy':'same-origin'};
function reply(body,status=200,headers={}){
 return new Response(body,{status,headers:{...base,...headers}});
}
const name='__Host-tideview';
const cookie=v=>({'Set-Cookie':name+'='+v+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+(v?2592000:0)});
async function valid(code,env){
 if(!env.VIEW_HASH||!/^[A-Z2-7]{20}$/.test(code))return false;
 const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(code));
 return Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('')===env.VIEW_HASH;
}
function summary(a){
 const {kind,eq,opening,dd,fees,funding,closed,wins,curve,status}=a;
 const positions=Object.entries(a.positions).map(([symbol,p])=>{
  const {qty,entry,stop,take,since,notional,initialMargin,leverage}=p;
  return {symbol,qty,entry,stop,take,since,notional,initialMargin,leverage};
 });
 return {kind,eq,opening,dd,fees,funding,closed,wins,curve,status,positions,entries:a.entries,ledger:a.ledger.slice(-30).reverse()};
}
export async function mobile(req,env){
 const {origin,pathname,searchParams}=new URL(req.url);
 if((pathname==='/m'||pathname==='/m/')&&req.method==='GET'){
  const nonce=crypto.randomUUID().replaceAll('-','');
  return reply(page.replaceAll('TIDENONCE',nonce),200,{'Content-Type':'text/html; charset=UTF-8',
   'Content-Security-Policy':"default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"});
 }
 if(req.method==='POST'&&['/m/login','/m/logout'].includes(pathname)){
  if(req.headers.get('Origin')!==origin||req.headers.get('X-Tide-View')!=='1')return reply(null,403);
  if(pathname==='/m/logout')return reply(null,204,cookie(''));
  const code=req.headers.get('X-Tide-Code')||'';
  return await valid(code,env)?reply(null,204,cookie(code)):reply(null,401);
 }
 if(pathname!=='/m/data'||req.method!=='GET')return reply(null,404);
 // Previous clients label array entries as 5m/15m. Clear their view until they reload the page.
 if(searchParams.get('v')!=='4')return reply(null,401);
 const code=(req.headers.get('Cookie')||'').split(';').map(s=>s.trim()).find(s=>s.startsWith(name+'='))?.slice(name.length+1)||'';
 if(!await valid(code,env))return reply(null,401);
 const obj=env.TIDE.get(env.TIDE.idFromName(RUN));
 const r=await obj.fetch('https://internal/snapshot');
 const {state:d,next}=await r.json();
 if(!d||d.version!==RUN||d.mode!=='paper'||d.venue!=='OKX'||d.accounts?.long?.kind!=='long'||d.accounts?.short?.kind!=='short')return reply(null,503);
 let grid=null;
 try{
  const gobj=env.TIDE.get(env.TIDE.idFromName(GRID_RUN));
  const response=await gobj.fetch('https://internal/grid/summary');
  const data=response.ok?await response.json():null;
  if(data?.version===GRID_RUN)grid=data;
 }catch{ /* The two swing books remain readable during a grid outage. */ }
 const {start,end,last,complete,finished,cloudCount,issues}=d;
 const v=d.volume23;
 const volume=v?{candidates:v.candidates,valid:v.valid,expired:v.expired,late:v.late,fallback:v.fallback,
  pending:v.candidates-v.valid-v.expired,limited:v.history.limited+v.recent.limited,blocked:v.blocked}:null;
 const quotes=Object.fromEntries(Object.entries(d.quotes).map(([s,q])=>[s,q.price]));
 return reply(JSON.stringify({start,end,last,complete,finished,cloudCount,issues,quotes,grid,volume,update23:d.update23,schema:4,version:d.version,positionPolicy:d.positionPolicy,signalPolicy:d.signalPolicy,swing:d.swing,signalClose:d.signalClose,
  now:Date.now(),alert:!!d.message,scheduled:!!next,gaps:d.gaps.length,
  accounts:[summary(d.accounts.long),summary(d.accounts.short)]}),200,{'Content-Type':'application/json; charset=UTF-8'});
}
