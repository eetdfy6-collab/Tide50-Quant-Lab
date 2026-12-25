// Additional diagnostics. No adjustment to signal thresholds after the June evaluation.
// Use the 145 control windows as reproducibility checks before extending to 175 start dates.
import {base,from,to,DAY,cn,x,pairs,H,M,FIVE,aggregate,collect,funds,tiers,lots} from './data.mjs';
import {sig} from './signals.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
function read(n){return fs.readFileSync(path.join(base,n),'utf8').replace(/^\uFEFF/,'')}
function inline(s){return 'data:text/javascript;base64,'+Buffer.from(s).toString('base64')}
function swap(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b)}
const url=n=>pathToFileURL(path.join(base,n)).href;
const begin0=from-30*DAY;
for(const s of pairs){
 const b=x[s],z=JSON.parse(read('holdout/'+s.slice(0,3)+'.json'));
 assert(z.end===from&&z.start===begin0-8*H&&z.m.length===43680&&z.deals.length===43680&&z.warm.length===100);
 for(let j=0;j<100;j++){const t=begin0+(j-100)*H;b.hour.set(t,[t,...z.warm[j]])}
 function insert(k,t,row){
  if(b[k].has(t)){
   const old=b[k].get(t);
   assert(row.every((v,j)=>Math.abs(v-old[j])<1e-7),[s,k,t].join(','));
  }else b[k].set(t,row);
 }
 for(let t=z.start;t<from;t+=M){
   const j=(t-z.start)/M;
   insert('m',t,[t,...z.m[j]]);insert('tick',t,[t,...z.deals[j]]);
 }
 for(let t=z.start;t<from;t+=FIVE){
  insert('five',t,aggregate(collect(b.m,t,M,5),t));
  insert('v',t,[t,0,0,0,0,collect(b.tick,t,M,5).reduce((n,r)=>n+r[5],0)]);
  if(t%H===0)insert('hour',t,aggregate(collect(b.m,t,M,60),t));
 }
 const all=new Map(b.f);
 for(const [t,r] of z.f){
  if(all.has(t))assert(Math.abs(r-all.get(t))<1e-12);
  all.set(t,r);
  if(t<from&&t>=begin0){
   if(!funds.has(t))funds.set(t,[]);
   funds.get(t).push({s,rate:r,price:b.m.get(t-M)[4]});
  }
 }
 b.f=[...all].sort((a,b)=>a[0]-b[0]);
 assert(z.f.length===92);
}
let month=read('signals.mjs').replaceAll('./data.mjs',url('data.mjs'));
month=swap(month,'let t=start;t<end;t+=Q','let t=from-30*24*H;t<from;t+=Q');
month=swap(month,'counts.A0,228','counts.A0,46');
const first=await import(inline(month));
for(const [t,row] of first.sig){assert(!sig.has(t));sig.set(t,row)}
const src=read('wait.mjs').split("let root=src('run.mjs');")[0].replaceAll("from './data.mjs'","from '"+url('data.mjs')+"'")+"\nexport {e};";
let {e}=await import(inline(src));
e=swap(e,"cap=mode==='fixed'?2:1","cap=mode==='risk'?1:2");
e=swap(e,"scaled=mode==='risk'||mode==='relative'","scaled=mode==='risk'||mode==='risk2'");
e=swap(e,"const budget=scaled?","const budget=mode==='equity'?5*eq:scaled?");
e=swap(e,"goal:mode==='relative'?N*.008:4","goal:mode==='equity'?Math.max(4,N*.008):4");
const {simulate}=await import(inline(e));
const original=new Set(read('rolling.csv').trim().split(/\r?\n/).slice(1));
assert.equal(original.size,1740);
const head=read('rolling.csv').split(/\r?\n/)[0];
const out=[head],summary=['strategy,mode,cost,june_end,june_dd,june_n,july_to_dec_end,july_to_dec_dd,july_to_dec_n'];
const fmt=v=>typeof v==='number'?Number(v.toFixed(7)):v??'';
let check=0;
for(const id of ['C0','C1','C3'])for(const mode of ['fixed','risk','risk2','equity'])for(const cost of [1,2]){
 let count=0;
 for(let begin=begin0;begin+31*DAY<=to;begin+=DAY){
  const {stat:a,trades}=simulate(id,begin,begin+31*DAY,mode,cost,1);
  const end=r=>a.breach?'':100+a.net+a.fees*r;
  const wins65=trades.filter(p=>p.net+p.fee*.65>0).length;
  for(const p of trades){
   assert(p.notional>0&&p.q*p.d>0&&p.time!==null);
   if(p.why==='TP')assert(p.net>=Math.max(4,p.notional*.008)-1e-7);
   assert(Math.abs(p.gross-p.fee-p.slip+p.funding-p.net)<1e-6);
  }
  const line=[id,mode,cost,a.lo,a.hi,a.n,a.w,end(0),end(.6),end(.65),a.low,a.dd,a.fees,a.slip,a.funding,a.tps,a.minTake,a.breach?.at,a.firstDenied,a.streak,wins65].map(fmt).join(',');
  if((mode==='fixed'||mode==='risk')&&begin>=from){assert(original.delete(line),line);check++}
  out.push(line);count++;
 }
 const both=[id,mode,cost];
 for(const [lo,hi] of [[begin0,from],[from,to]]){
  const {stat:a}=simulate(id,lo,hi,mode,cost);
  both.push(a.breach?'':fmt(100+a.net),fmt(a.dd),a.n);
 }
 summary.push(both.join(','));
 assert.equal(count,175);
 console.log(id,mode,cost,count,check);
}
assert(!original.size&&check===1740&&out.length===4201);
for(const [name,content] of [['launch.csv',out],['size-compare.csv',summary]]){
 const f=path.join(base,name),text='\ufeff'+content.join('\r\n')+'\r\n';
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,text,{flag:'wx'});
 assert.equal(fs.readFileSync(f,'utf8'),text);
}
console.log('PASS launch 4200 controls 1740');
