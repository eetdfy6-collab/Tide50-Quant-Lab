import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
export const home=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..','frozen','base');
process.env.TIDE_BARS=path.join(home,'archive/frozen/core/inputs/wave100');
process.env.TIDE_CODE=path.join(home,'archive/frozen/core/inputs/code');
export const {M,H,DAY,from,Q,to,cn,pairs,map,x,funds,date,aggregate,collect,FIVE,lots,tiers,bars}=await import('../frozen/base/archive/frozen/core/data.mjs');
export const unseen=process.argv.includes('--unseen');
export const nov=process.argv.includes('--nov');
export const fresh=unseen||nov||process.argv.includes('--new');
export const may=process.argv.includes('--may'),reserve=fresh||may||process.argv.includes('--reserve');
export const march=process.argv.includes('--march'),test=process.argv.includes('--april')||march;
export const begin=unseen?Date.parse('2025-09-01T00:00:00+08:00'):nov?Date.parse('2025-11-01T00:00:00+08:00'):fresh?Date.parse('2025-12-01T00:00:00+08:00'):may?date('05-01'):reserve?date('01-01'):march?date('03-01'):test?date('04-01'):date('06-01'),until=unseen?Date.parse('2025-11-01T00:00:00+08:00'):nov?Date.parse('2025-12-01T00:00:00+08:00'):fresh?date('01-01'):may?date('06-01'):reserve?date('03-01'):march?date('04-01'):test?date('05-01'):to;
assert(!process.argv.includes('--june'));
for(const s of pairs){
 const b=x[s],file=path.join(home,unseen?'../../hold':nov?'../nov':fresh?'../new':may?'may':reserve?'hold':march?'archive/frozen/march':test?'archive/frozen/april':'archive/frozen/core/holdout',s.slice(0,3)+'.json');
 const z=JSON.parse(fs.readFileSync(file,'utf8'));
 const end=reserve||test?until:from;
 assert(z.end===end&&z.start===begin-8*H&&z.m.length===(end-z.start)/M&&z.deals.length===z.m.length&&z.warm.length===100);
 const add=(name,t,row)=>{
  if(b[name].has(t))assert(row.every((v,i)=>Math.abs(v-b[name].get(t)[i])<1e-7));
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
  if(t>=begin&&(t<end||(test||reserve)&&t===end)){
   if(!funds.has(t))funds.set(t,[]);
   funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});
  }
 }
 assert.equal(z.f.length,(end-z.start)/(8*H)+1);
 b.f=[...all].sort((a,b)=>a[0]-b[0]);
}
console.log('INPUT',cn(begin),cn(until),(until-begin)/M,'minutes per symbol');
