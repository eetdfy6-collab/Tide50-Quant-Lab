import {DurableObject} from 'cloudflare:workers';
import {quarter,sample,advance,M,Q,DAY} from './feed.mjs';
const json=(r,status=200)=>Response.json(r,{status,headers:{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}});
const reject=()=>new Response('Not found',{status:404});
const summary=e=>String(e.message||'data error').replace(/https?:\S+/g,'').slice(0,99);
const T0=t=>t-t%M;
export class ShadowResearch extends DurableObject{
 constructor(ctx,env){
  super(ctx,env);this.db=ctx.storage;this.sql=ctx.storage.sql;this.busy=false;
  this.sql.exec("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL)");
  this.sql.exec("CREATE TABLE IF NOT EXISTS minutes(t INTEGER PRIMARY KEY,v TEXT NOT NULL)");
 }
 get(k){const r=this.sql.exec('SELECT v FROM meta WHERE k=?',k).toArray();return r.length?JSON.parse(r[0].v):null}
 put(k,v){this.sql.exec("INSERT OR REPLACE INTO meta(k,v) VALUES(?,?)",k,JSON.stringify(v))}
 async fetch(req){
  const url=new URL(req.url),path=url.pathname;
  const info=this.get('info');
  if(path==='/status'&&req.method==='GET')return json({info,latest:this.get('latest'),next:await this.db.getAlarm(),bytes:this.sql.databaseSize,now:Date.now()});
  if(path==='/page'&&req.method==='GET'){
   const a=Number(url.searchParams.get('after')||0);
   if(!Number.isSafeInteger(a)||a<0)return reject();
   const rows=this.sql.exec('SELECT v FROM minutes WHERE t>? ORDER BY t LIMIT 240',a).toArray().map(x=>JSON.parse(x.v));
   return json({rows});
  }
  if(req.method!=='POST'||this.busy)return json({busy:this.busy},409);
  const now=Date.now(),t=T0(now);
  if(path==='/start'){
   if(info)return json({already:true,info});
   const seed=await req.json();
   if(!Array.isArray(seed.lows)||seed.lows.length>3200||!Number.isSafeInteger(seed.last)||seed.last%Q!==0||Math.abs(t-13*Q-seed.last)>20*Q||seed.lows.some(([u,d],i)=>!Number.isSafeInteger(u)||u%Q||u>seed.last||![1,0].includes(d)||(i>0&&u<=seed.lows[i-1][0])))return json({error:'invalid seed'},422);
   const start=t+(now-t>15000?M:0);
   const init={start,end:start+100*DAY,ok:0,errors:0,streak:0,halt:false,stopped:false,last:null,lastTry:null,missing:0,rejected:0,triggers:0};
   const next=Math.max(now+1200,start+9500);
   await this.db.setAlarm(next);
   this.db.transactionSync(()=>{this.put('seed',seed);this.put('info',init)});
   return json({info:init,next});
  }
  if(!info||info.stopped)return reject();
  if(path==='/resume'||path==='/halt'){
   info.halt=path==='/halt';this.put('info',info);
   if(!(await this.db.getAlarm())&&now<info.end)await this.db.setAlarm(t+M+9500);
   return json({info});
  }
  if(path==='/stop'){info.stopped=true;this.put('info',info);await this.db.deleteAlarm();return json({info})}
  return reject();
 }
 async alarm(){
  const db=this.db,now=Date.now(),t=T0(now);
  const info=this.get('info');
  if(!info||info.stopped||t<info.start)return;
  if(t>info.end+60*M||info.triggers>=144061||this.sql.databaseSize>=512*1024*1024){
   info.stopped=true;info.reason='observation limit';this.put('info',info);await db.deleteAlarm();return;
  }
  // Schedule the next attempt before any exchange fetch. At most one attempt per minute.
  await db.setAlarm(t+M+9500);
  if(info.lastTry>=t||this.busy)return;
  if(now-t<5000){await db.setAlarm(t+9500);return}
  this.busy=true;
  info.lastTry=t;info.triggers++;this.put('info',info);
  try{
   if(now-t>37000)throw Error('late alarm');
   let cache=this.get('cache'),seed=this.get('seed');
   if(!cache||cache.bar!==t-t%Q){
    cache=await quarter(cache,t);seed=await advance(seed,cache);
    db.transactionSync(()=>{this.put('cache',cache);this.put('seed',seed)});
   }
   const prev=this.get('state');
   if(prev&&prev.last<t&&t>=info.end)for(const d of Object.values(prev.accounts)){
    d.end=info.end;d.span=d.end-d.start;
   }
   const o=await sample(prev,cache,seed,t,info.halt||t>=info.end);
   const seen=Date.now();
   if(seen-t>=45000)throw Error('late snapshot');
   if(!prev&&t!==info.start){info.first=t;info.start=t;info.end=t+100*DAY}
   info.ok++;info.last=t;info.streak=0;
   info.missing=Math.max(0,1+(t-info.start)/M-info.ok);info.rejected+=o.rejects.length;
   const row={t,seen,delayMs:seen-t,cycleMs:seen-now,quotes:o.quotes,gap:o.gap,fresh:o.fresh,halt:info.halt,indicators:o.indicators,accounts:o.snapshot,events:o.events,rejections:o.rejects};
   if(t>=info.end||Object.values(o.snapshot).every(q=>q.complete)){info.stopped=true;info.reason='finished'}
   db.transactionSync(()=>{
    this.sql.exec('INSERT INTO minutes(t,v) VALUES(?,?)',t,JSON.stringify(row));
    this.put('state',o.state);this.put('latest',row);this.put('info',info);
   });
   if(info.stopped)await db.deleteAlarm();
  }catch(e){
   const meta=this.get('info');meta.errors++;meta.streak++;meta.lastError=summary(e);meta.errorTime=t;
   this.put('info',meta);
   this.sql.exec('INSERT OR IGNORE INTO minutes(t,v) VALUES(?,?)',t,JSON.stringify({t,error:meta.lastError}));
   if(meta.streak>=6)await db.setAlarm(t+Math.min(15,meta.streak)*M+9500);
  }finally{this.busy=false}
 }
}
export default {
 async fetch(req,env){
  const path=new URL(req.url).pathname;
  if(!['/start','/status','/page','/halt','/resume','/stop'].includes(path))return reject();
  const b=req.headers.get('Authorization')||'';
  if(!/^Bearer [a-zA-Z0-9_-]{43}$/.test(b))return reject();
  const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(b.slice(7)));
  const check=Array.from(new Uint8Array(h),a=>a.toString(16).padStart(2,'0')).join('');
  if(check!==env.AUDIT_HASH)return reject();
  return env.SHADOW.get(env.SHADOW.idFromName('paper-100-days-v1')).fetch(req);
 }
};
