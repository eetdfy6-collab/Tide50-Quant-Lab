// Public history only. No control plane, exchange account or API key.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL,fileURLToPath} from 'node:url';
import path from 'node:path';
import assert from 'node:assert/strict';
export const base=fileURLToPath(new URL('.',import.meta.url));
const src=process.env.TIDE_BARS||'inputs/wave100';
const cloud=process.env.TIDE_CODE||'inputs/code';
export const hashes={};
export function verified(file,key,digest){
 const b=fs.readFileSync(file);
 hashes[key]=createHash('sha256').update(b).digest('hex');
 if(digest)assert.equal(hashes[key],digest.toLowerCase(),key);
 return b.toString('utf8').replace(/^\uFEFF/,'');
}
verified(path.join(base,'protocol.md'),'protocol','80E27E956A9138877BF6B44C613DBC2B460ADC9E616F99908105D7A4572160CE');
const r=path.resolve(cloud,'rules.mjs'),u=path.resolve(src,'run.mjs');
verified(r,'signals','634CD9058DE9F5AE4D08EB92434684F9E4E76A734E23ADB6158C100F6BB7E13F');
verified(path.join(cloud,'engine.mjs'),'liveEngine','38DC4EB48B155BD435CB42302659D2599C452040B0D1ED27608CC66103E803FD');
export const {derive,SPAN:Q}=await import(pathToFileURL(r));
const text=verified(u,'loader','D51AEF7A09D363D1F8D36B59E66B63F343C95803CB3A5B30B0BF93AE1A92FFD9');
const loader=text.split('function ema(hrs)')[0].replaceAll('./rules.mjs',pathToFileURL(r).href).replaceAll('import.meta.url',JSON.stringify(pathToFileURL(u).href));
for(const folder of ['aug','inputs','marks','tape','prior','spec'])for(const file of fs.readdirSync(path.join(src,folder)).filter(n=>n.endsWith('.json')).sort())verified(path.join(src,folder,file),folder+'/'+file);
const old=await import('data:text/javascript;base64,'+Buffer.from(loader+'\nexport {M,H,DAY,from,cut,to,pairs,map,x,bars,FIVE,aggregate,collect,lots,tiers};').toString('base64'));
export const {M,H,DAY,from,cut,to,pairs,map,bars,FIVE,aggregate,collect,lots,tiers}=old;
export const date=s=>Date.parse('2026-'+s+'T00:00:00+08:00');
export const cn=t=>new Date(t+8*H).toISOString().slice(0,16).replace('T',' ');
export const blind=process.argv.includes('--june');
export const start=blind?date('06-01'):from,end=blind?from:date('12-24')+21*H;
export const x=blind?map(s=>({m:new Map(),tick:new Map(),hour:new Map(),five:new Map(),v:new Map(),f:[]})):old.x;
for(const s of pairs){
 const key=(blind?'holdout/':'forward/')+s.slice(0,3)+'.json',b=x[s];
 const z=JSON.parse(verified(path.join(base,key),key));
 assert.equal(z.start,blind?start-8*H:to);assert.equal(z.end,end);
 assert.equal(z.m.length,(z.end-z.start)/M);assert.equal(z.m.length,z.deals.length);
 if(blind){
  assert.equal(z.warm.length,100);
  z.warm.forEach((v,j)=>{const t=start+(j-100)*H;assert(v.length===4);b.hour.set(t,[t,...v])});
 }
 for(let t=z.start;t<z.end;t+=M){
  const j=(t-z.start)/M;
  for(const a of [z.m[j],z.deals[j]])assert(a.every(Number.isFinite)&&a[2]>0&&a[2]<=Math.min(a[0],a[3])&&a[1]>=Math.max(a[0],a[3]));
  assert(z.deals[j].length===5&&z.deals[j][4]>=0);
  b.m.set(t,[t,...z.m[j]]);b.tick.set(t,[t,...z.deals[j]]);
 }
 for(let t=z.start;t<z.end;t+=FIVE){
  b.five.set(t,aggregate(collect(b.m,t,M,5),t));
  b.v.set(t,[t,0,0,0,0,collect(b.tick,t,M,5).reduce((a,v)=>a+v[5],0)]);
  if(t%H===0){
   const h=aggregate(collect(b.m,t,M,60),t);
   if(b.hour.has(t))assert.deepEqual(h,b.hour.get(t));
   b.hour.set(t,h);
  }
 }
 b.f=b.f.filter(a=>a[0]<z.start).concat(z.f);
 assert(b.f.every(([t,f],j)=>Number.isFinite(f)&&(!j||(t>b.f[j-1][0]&&t-b.f[j-1][0]<=8*H))));
 assert(b.f[0][0]<=start&&b.f.at(-1)[0]>=end-8*H);
 if(blind){
  let gap=0;
  for(let t=from-8*H;t<from;t+=M)for(const k of ['m','tick'])if(x[s][k].get(t).some((v,i)=>Math.abs(v-old.x[s][k].get(t)[i])>1e-7))gap++;
  console.log('overlap',s,gap);assert.equal(gap,0);
 }
}
export const funds=new Map();
for(const s of pairs)for(const [t,rate] of x[s].f)if(t>=start&&t<=end){
 if(!funds.has(t))funds.set(t,[]);
 funds.get(t).push({s,rate,price:x[s].m.get(t-M)[4]});
}
console.log('bars',cn(start),cn(end),(end-start)/M,'per symbol');
