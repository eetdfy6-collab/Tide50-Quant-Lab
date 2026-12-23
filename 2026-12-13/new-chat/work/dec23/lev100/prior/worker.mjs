import {GRID_RUN} from './grid.mjs';
import {gridAlarm,gridRequest} from './grid-runtime.mjs';
import {DurableObject} from 'cloudflare:workers';
import {ok,check,finish,event} from './engine.mjs';
import {refresh,createPaper} from './okx.mjs';
import {mobile} from './mobile.mjs';
import {RUN,FROM,UNTIL} from './rules.mjs';
const json=(v,status=200)=>Response.json(v,{status,headers:{'cache-control':'no-store'}});
const fail=()=>new Response('Not found',{status:404});
const trace=e=>String(e.message||'network error').slice(0,140);
export class Tide extends DurableObject {
 async execute(req){
  const storage=this.ctx.storage, route=new URL(req.url).pathname;
  if(route.startsWith('/grid/'))return gridRequest(this,req,route);
  const d=await storage.get('ledger');
  if(route==='/snapshot'&&req.method==='GET'){
   return json({state:d||null,next:await storage.getAlarm()});
  }
  if(this.busy)return json({error:'正在更新，稍后重试'},409);
  this.busy=true;
  try{
   if(route==='/start'&&req.method==='POST'){
    if(d)return json({state:d,next:await storage.getAlarm(),already:true});
    const raw=await req.text();ok(raw.length<500000);
    const opts=JSON.parse(raw);
    ok(opts.venue==='OKX'&&opts.run===RUN&&Date.now()>=FROM&&Date.now()<UNTIL,'仅接受本次多空波段模拟');
    const first=createPaper();
    const cache=await refresh(first,null);
    check(first,Date.now());
    first.cloudStart=first.last;first.cloudCount=1;
    event(first,first.last,'OKX 独立波段启动，只做多和只做空各 50 USDT');
    const next=Math.min(first.end,Math.ceil((first.last+45000-32000)/60000)*60000+32000);
    await storage.transaction(async tx=>{await tx.put({ledger:first,cache});await tx.setAlarm(next)});
    return json({state:first,next});
   }
   if(route==='/stop'&&req.method==='POST'&&d){
    finish(d,Date.now(),'云端手动停止');
    await storage.transaction(async tx=>{await tx.put('ledger',d);await tx.deleteAlarm()});
    return json({state:d,next:null});
   }
   return fail();
  }catch(e){return json({error:trace(e)},422)}
  finally{this.busy=false}
 }
 async fetch(req){return this.execute(req)}
 async alarm(){
  const storage=this.ctx.storage;
  if(this.busy){await storage.setAlarm(Date.now()+5000);return}
  this.busy=true;
  try{
   const d=await storage.get('ledger');
   if(!d){
    const grid=await storage.get('btcGrid');
    if(grid)return await gridAlarm(this,grid);
   }
   if(!d||d.complete){await storage.deleteAlarm();return}
   const now=Date.now();
   if(now>=d.end){
    finish(d,now,'到达原定结算时间');
    await storage.transaction(async tx=>{await tx.put('ledger',d);await tx.deleteAlarm()});return;
   }
   if(now-d.last<45000){await storage.setAlarm(Math.min(d.end,d.last+60000));return}
   await storage.setAlarm(Math.min(d.end,now+90000));
   const cache=await storage.get('cache');
   let out=d,updated=cache;
   try{
    const copy=structuredClone(d);
    updated=await refresh(copy,cache);
    check(copy,Date.now());
    copy.cloudCount++;copy.failures=0;out=copy;
   }catch(e){
    updated=cache;d.issues++;d.failures=(d.failures||0)+1;d.message=trace(e);
    if(d.failures===1||d.failures%30===0)event(d,Date.now(),'云端本轮暂停 · '+d.message);
   }
   const end=Date.now()>=d.end;
   if(end)finish(out,Date.now(),'到达原定结算时间');
   await storage.transaction(async tx=>{
    await tx.put('ledger',out);
    if(updated!==cache&&updated)await tx.put('cache',updated);
    if(out.complete)await tx.deleteAlarm();
    else await tx.setAlarm(Math.min(d.end,Math.max(Date.now()+1000,now+(out.failures>=3?180000:60000))));
   });
  }finally{this.busy=false}
 }
}
export default {
 async fetch(request,env){
  if(new URL(request.url).pathname.startsWith('/m'))return mobile(request,env);
  const auth=request.headers.get('authorization')||'';
  if(!/^Bearer [a-zA-Z0-9_-]{43}$/.test(auth))return fail();
  const buf=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(auth.slice(7)));
  const hash=Array.from(new Uint8Array(buf),n=>n.toString(16).padStart(2,'0')).join('');
  if(!env.CONTROL_HASH||env.CONTROL_HASH!==hash)return fail();
  if(['/grid/launch','/grid/snapshot','/grid/settle'].includes(new URL(request.url).pathname))
   return env.TIDE.get(env.TIDE.idFromName(GRID_RUN)).fetch(request);
  if(!['/start','/stop','/snapshot'].includes(new URL(request.url).pathname))return fail();
  return env.TIDE.get(env.TIDE.idFromName(RUN)).fetch(request);
 }
};

