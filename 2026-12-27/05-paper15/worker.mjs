import {DurableObject} from 'cloudflare:workers';
import {migratePaper,create,tick,finish,check,ok,note,mark,settle,RUN,LIFE,M} from './engine.mjs';
import {observe} from './market.mjs';
import {mobile} from './mobile.mjs';
const json=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}});
const reject=()=>new Response('Not found',{status:404});
const sanitize=e=>String(e.message||'采样失败').replace(/https?:\/\/\S+/g,'').slice(0,130);
const alarmTime=(d,t)=>Math.min(d.end,Math.max(Date.now()+2000,t+M*(d.failures>=3?3:1)));
const width=48;
async function load(storage){
 const meta=await storage.get('run');if(!meta)return null;
 const {pages,...d}=meta;d.ledger=[];
 if(pages){
  const keys=Array.from({length:pages},(_,j)=>'trade-'+j);
  const vals=await storage.get(keys);
  for(const k of keys)d.ledger.push(...vals.get(k));
 }
 migratePaper(d,Date.now());check(d);return d;
}
async function save(storage,d,cache,next,old){
 check(d);
 const {ledger,...meta}=d;
 const pages=Math.ceil(ledger.length/width);
 const writes={run:{...meta,pages}};
 if(cache)writes.cache=cache;
 if(ledger.length!==old||d.settlements.length!==d.fundWritten){
  for(let j=0;j<pages;j++)writes['trade-'+j]=ledger.slice(j*width,(j+1)*width);
 }
 writes.run.fundWritten=d.settlements.length;
 await storage.transaction(async tx=>{
  await tx.put(writes);
  if(next)await tx.setAlarm(next);else await tx.deleteAlarm();
 });
}
export class Paper15 extends DurableObject {
 async fetch(req){
  const path=new URL(req.url).pathname,db=this.ctx.storage;
  if(path==='/snapshot'&&req.method==='GET')return json({state:await load(db),next:await db.getAlarm(),now:Date.now()});
  if(req.method!=='POST'||!['/start','/stop'].includes(path))return reject();
  if(this.busy)return json({error:'采样中，请稍后重试'},409);
  this.busy=true;
  try{
   const {version}=await req.json();if(version!==RUN)return reject();
   let d=await load(db);
   if(path==='/start'){
    if(d)return json({already:true,state:d,next:await db.getAlarm()});
    const cache={};d=create(Date.now());
    const sample=await observe(d,cache);
    ok(!sample.warning&&sample.inds,'初始行情延迟');
    d.start=sample.t;d.last=d.start;d.end=d.start+LIFE;
    tick(d,sample);ok(!d.entries);
    note(d,d.start,'独立模拟 · 从 100 U 开始');
    const next=Math.min(d.end,Math.ceil((d.start+32000)/M)*M+13000);
    await save(db,d,cache,next,0);
    return json({state:d,next});
   }
   if(!d)return reject();
   const old=d.ledger.length;
   if(!d.complete)finish(d,Date.now(),'本机手动结算');
   await save(db,d,null,null,old);return json({state:d,next:null});
  }catch(e){return json({error:sanitize(e)},422)}
  finally{this.busy=false}
 }
 async alarm(){
  const db=this.ctx.storage;
  if(this.busy){await db.setAlarm(Date.now()+12000);return}
  this.busy=true;
  try{
   const now=Date.now();
   await db.setAlarm(now+115000);
   let d=await load(db);
   if(!d||d.complete){await db.deleteAlarm();return}
   const old=d.ledger.length;
   if(now>=d.end){finish(d,now,'15 天到期 · 最后有效报价');await save(db,d,null,null,old);return}
   if(now-d.last<40000){await db.setAlarm(Math.min(d.end,d.last+M));return}
   let cache;
   try{
    const a=structuredClone(d),c=await db.get('cache')||{};
    const o=await observe(a,c);
    if(o.t<d.end){
     tick(a,o);check(a);d=a;cache=c;
    }
   }catch(e){
    d.failures++;d.issues++;d.message=sanitize(e);
    if(d.failures===1||d.failures%30===0)note(d,Date.now(),d.message);
   }
   if(Date.now()>=d.end)finish(d,d.end,'15 天到期 · 最后有效报价');
   await save(db,d,cache,d.complete?null:alarmTime(d,now),old);
  }finally{this.busy=false}
 }
}
export async function matches(s,ref){
 if(!s||!ref)return false;
 const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));
 return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')===ref;
}
export default {
 async fetch(req,env){
  const path=new URL(req.url).pathname;
  const obj=()=>env.PAPER.get(env.PAPER.idFromName(RUN));
  if(path==='/m'||path.startsWith('/m/'))return mobile(req,env,obj,matches);
  if(!['/start','/stop','/snapshot'].includes(path))return reject();
  const b=req.headers.get('Authorization')||'';
  if(!/^Bearer [a-zA-Z0-9_-]{43}$/.test(b)||!(await matches(b.slice(7),env.CONTROL_HASH)))return reject();
  if(req.method==='POST'&&Number(req.headers.get('Content-Length')||0)>200)return reject();
  return obj().fetch(req);
 }
};
