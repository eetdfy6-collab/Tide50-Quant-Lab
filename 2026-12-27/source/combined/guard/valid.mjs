import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
export const home=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..','prior','archive','prior','base','prior','frozen','base');
process.env.TIDE_BARS=path.join(home,'archive/frozen/core/inputs/wave100');
process.env.TIDE_CODE=path.join(home,'archive/frozen/core/inputs/code');
export const {M,H,DAY,from,Q,to,cn,pairs,map,x,funds,date,aggregate,collect,FIVE,lots,tiers,bars}=await import('../prior/archive/prior/base/prior/frozen/base/archive/frozen/core/data.mjs');
export const group=process.argv[2],full=group==='dev'||group==='all',join=full,hold=false,oos=group==='new';
assert(['all','dev','new'].includes(group));
export const extra=group==='fresh',unseen=oos||extra||group==='isolated'||hold;
export const nov=process.argv.includes('--nov');
export const fresh=unseen||nov||process.argv.includes('--new');
export const may=process.argv.includes('--may'),reserve=fresh||may||process.argv.includes('--reserve');
export const march=process.argv.includes('--march'),test=process.argv.includes('--april')||march;
const winter=process.argv.includes('--winter'),jan=winter||process.argv.includes('--jan'),early=jan||process.argv.includes('--early'),holdMay=early||process.argv.includes('--holdMay'),holdNew=holdMay||process.argv.includes('--holdNew'),holdOct=holdNew||process.argv.includes('--holdOct'),hold23=holdOct||process.argv.includes('--hold23'),janfeb=hold23||process.argv.includes('--janfeb'),march24=janfeb||process.argv.includes('--march24'),april24=march24||process.argv.includes('--april24'),may24=april24||process.argv.includes('--may24'),june24=may24||process.argv.includes('--june24'),july=june24||process.argv.includes('--july'),august=july||process.argv.includes('--august'),sept=august||process.argv.includes('--sept'),outside=sept||process.argv.includes('--outside'),external=outside||process.argv.includes('--hold');
export const begin=winter?Date.parse('2022-10-07T00:00:00+08:00'):jan?Date.parse('2023-01-05T00:00:00+08:00'):early?Date.parse('2023-03-06T00:00:00+08:00'):holdMay?Date.parse('2023-05-05T00:00:00+08:00'):holdNew?Date.parse('2023-07-04T00:00:00+08:00'):holdOct?Date.parse('2023-09-02T00:00:00+08:00'):hold23?Date.parse('2023-11-01T00:00:00+08:00'):janfeb?Date.parse('2024-01-01T00:00:00+08:00'):march24?Date.parse('2024-03-01T00:00:00+08:00'):april24?Date.parse('2024-04-01T00:00:00+08:00'):may24?Date.parse('2024-05-01T00:00:00+08:00'):june24?Date.parse('2024-06-01T00:00:00+08:00'):july?Date.parse('2024-07-01T00:00:00+08:00'):august?Date.parse('2024-08-01T00:00:00+08:00'):sept?Date.parse('2024-09-01T00:00:00+08:00'):outside?Date.parse('2024-10-01T00:00:00+08:00'):external?Date.parse('2024-12-01T00:00:00+08:00'):Date.parse(group!=='dev'?'2025-01-01T00:00:00+08:00':full||oos?'2025-03-01T00:00:00+08:00':join||hold?'2025-05-01T00:00:00+08:00':extra?'2025-07-01T00:00:00+08:00':unseen?'2025-09-01T00:00:00+08:00':'2025-11-01T00:00:00+08:00'),until=winter?Date.parse('2022-12-06T00:00:00+08:00'):jan?Date.parse('2023-03-06T00:00:00+08:00'):early?Date.parse('2023-05-05T00:00:00+08:00'):holdMay?Date.parse('2023-07-04T00:00:00+08:00'):holdNew?Date.parse('2023-09-02T00:00:00+08:00'):holdOct?Date.parse('2023-11-01T00:00:00+08:00'):hold23?Date.parse('2023-12-31T00:00:00+08:00'):janfeb?Date.parse('2024-03-01T00:00:00+08:00'):march24?Date.parse('2024-04-01T00:00:00+08:00'):april24?Date.parse('2024-05-01T00:00:00+08:00'):may24?Date.parse('2024-06-01T00:00:00+08:00'):june24?Date.parse('2024-07-01T00:00:00+08:00'):july?Date.parse('2024-08-01T00:00:00+08:00'):august?Date.parse('2024-09-01T00:00:00+08:00'):sept?Date.parse('2024-10-01T00:00:00+08:00'):outside?Date.parse('2024-12-01T00:00:00+08:00'):external?Date.parse('2025-01-01T00:00:00+08:00'):oos?Date.parse('2025-03-01T00:00:00+08:00'):hold?Date.parse('2025-07-01T00:00:00+08:00'):extra?Date.parse('2025-09-01T00:00:00+08:00'):unseen?Date.parse('2025-11-01T00:00:00+08:00'):extent();
function extent(){return process.argv.includes('--fresh')?JSON.parse(fs.readFileSync(new URL('../prior/fresh/BTC.json',import.meta.url))).end:to}
const nov1=Date.parse('2025-11-01T00:00:00+08:00'),dec1=Date.parse('2025-12-01T00:00:00+08:00');
const chunks=unseen?[[begin,until,oos?'../../../../../../jan':hold?'../../../../hold':extra?'../../../fresh':'../../hold']]:[[nov1,dec1,'../nov'],[dec1,date('01-01'),'../new'],[date('01-01'),date('03-01'),'hold'],[date('03-01'),date('04-01'),'archive/frozen/march'],[date('04-01'),date('05-01'),'archive/frozen/april'],[date('05-01'),date('06-01'),'may'],[date('06-01'),from,'archive/frozen/core/holdout']];
if(join){
 const j=Date.parse('2025-07-01T00:00:00+08:00'),p=Date.parse('2025-09-01T00:00:00+08:00');
 const may1=Date.parse('2025-05-01T00:00:00+08:00');
 chunks.unshift([may1,j,'../../../../hold'],[j,p,'../../../fresh'],[p,nov1,'../../hold']);
}
const march1=Date.parse('2025-03-01T00:00:00+08:00');
if(full)chunks.unshift([march1,Date.parse('2025-05-01T00:00:00+08:00'),'../../../../../march']);
if(group==='all')chunks.unshift([begin,march1,'../../../../../../jan']);
if(external)chunks.splice(0,chunks.length,[begin,until,path.relative(home,path.resolve(winter?'guard/nov':jan?'room/jan':early?'flow/march':holdMay?'waves/holdMay':holdNew?'tap/holdNew':holdOct?'edgeLong/holdOct':hold23?'momentum/hold23':janfeb?'janfeb':march24?'march24':april24?'april24':may24?'may24':june24?'june':july?'july':august?'august':sept?'fresh':outside?'outside':'reserve'))]);
let overlap=0;
for(const [begin,end,folder] of chunks)for(const s of pairs){
 const b=x[s],file=path.join(home,folder,s.slice(0,3)+'.json');
 const z=JSON.parse(fs.readFileSync(file,'utf8'));

 assert(z.end===end&&z.start===begin-8*H&&z.m.length===(end-z.start)/M&&z.deals.length===z.m.length&&z.warm.length===100);
 const add=(name,t,row)=>{
  if(b[name].has(t)){overlap++;assert(row.every((v,i)=>Math.abs(v-b[name].get(t)[i])<1e-7),[s,name,cn(t)])}
  else b[name].set(t,row);
 };
 z.warm.forEach((r,i)=>{const t=begin+(i-100)*H;add('hour',t,[t,...r])});
 for(let t=z.start;t<end;t+=M){
  const i=(t-z.start)/M;
  add('m',t,[t,...z.m[i]]);add('tick',t,[t,...z.deals[i]]);
 }
 for(let t=z.start;t<end;t+=FIVE){
  add('five',t,aggregate(collect(b.m,t,M,5),t));
  add('v',t,[t,0,0,0,0,collect(b.tick,t,M,5).reduce((n,a)=>n+a[5],0)]);
  if(t%H===0)add('hour',t,aggregate(collect(b.m,t,M,60),t));
 }
 const all=new Map(b.f);
 for(const [t,rate] of z.f){
  if(all.has(t))assert(Math.abs(rate-all.get(t))<1e-12);
  all.set(t,rate);
  if(t>=begin&&(t<end||(unseen||external)&&t===end)){
   if(!funds.has(t))funds.set(t,[]);
   funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});
  }
 }
 assert.equal(z.f.length,(end-z.start)/(8*H)+1);
 b.f=[...all].sort((a,b)=>a[0]-b[0]);
}
if(until>to){
 const prev=date('12-24')+21*H;
 for(const s of pairs){
  const b=x[s],z=JSON.parse(fs.readFileSync(new URL('../prior/fresh/'+s.slice(0,3)+'.json',import.meta.url)));
  assert(z.start<=to-H&&z.end===until&&until%Q===0&&z.m.length===z.deals.length&&z.start+z.m.length*M===until);
  for(let t=z.start;t<until;t+=M){
   for(const [k,a] of [['m',z.m],['tick',z.deals]]){
    const row=[t,...a[(t-z.start)/M]];
    assert(row.every(Number.isFinite)&&row[3]>0&&row[3]<=Math.min(row[1],row[4])&&row[2]>=Math.max(row[1],row[4]));
    if(t<prev)assert.deepEqual(b[k].get(t),row);else b[k].set(t,row)
   }
  }
  for(let t=prev;t<until;t+=FIVE){
   b.five.set(t,aggregate(collect(b.m,t,M,5),t));
   b.v.set(t,[t,0,0,0,0,collect(b.tick,t,M,5).reduce((sum,r)=>sum+r[5],0)]);
   if(t%H===0&&t+H<=until)b.hour.set(t,aggregate(collect(b.m,t,M,60),t));
  }
  for(const [t,rate] of z.f){
   if(t<prev)continue;
   assert(t<=until&&Number.isFinite(rate));
   if(!funds.has(t))funds.set(t,[]);
   assert(!funds.get(t).some(v=>v.s===s));
   funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});
   b.f.push([t,rate])
  }
 }
}
console.log('INPUT',cn(begin),cn(until),(until-begin)/M,'minutes per symbol');

for(let t=begin;t<until;t+=M){
 for(const s of pairs)assert(x[s].m.has(t)&&x[s].tick.has(t));
 if(t%(8*H)===0)assert.equal(new Set(funds.get(t)?.map(v=>v.s)).size,2);
 if(funds.has(t))assert.equal(funds.get(t).length,2);
}
console.log('PASS continuity',overlap);
