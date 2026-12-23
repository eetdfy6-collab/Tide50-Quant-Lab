// Anonymous local research only, no order routing.
import assert from 'node:assert/strict';
import fs from 'node:fs';import {pathToFileURL,fileURLToPath} from 'node:url';
const base=fileURLToPath(new URL(".",import.meta.url));
const read=n=>JSON.parse(fs.readFileSync(base+n,'utf8').replace(/^\uFEFF/,''));
const {derive,SPAN}=await import(new URL('../../../rules.mjs',import.meta.url));
const stage=process.argv[3]||'main',sep=stage.startsWith('sep');
const iso=d=>Date.parse('2026-'+d+'T00:00:00+08:00');
process.chdir(process.argv[2]);
const {map,pairs,market,bars,rules,end,H,DAY,M,FIVE}=await import(pathToFileURL(process.argv[2]+'/common.mjs'));
const specs=read('spec/okx_public.json').instruments.data;
const lots=map(s=>{
 const a=specs.find(v=>v.instId===s.slice(0,-4)+'-USDT-SWAP');
 assert(a&&a.ctType==='linear'&&a.state==='live'&&+a.lever>=30&&a.ctValCcy===s.slice(0,-4));
 const unit=a.ctMult*a.ctVal;
 return {contractStep:+a.lotSz,tick:+a.tickSz,step:+a.lotSz*unit,min:a.minSz*unit,max:a.maxMktSz*unit}
});
const from=sep?iso('09-01'):iso('10-01'),to=sep?iso('10-01'):iso('12-23')+10*H;
const cut=iso('12-18');
const ix=(s)=>s.slice(0,-4);
const combine=(arr,t,n,sp)=>{
 const rows=Array.from({length:n},(_,j)=>arr.get(t+sp*j));assert(rows.every((r,j)=>r&&r[0]===t+sp*j));
 return [t,rows[0][1],Math.max(...rows.map(r=>r[2])),Math.min(...rows.map(r=>r[3])),rows.at(-1)[4]];
};
const x=map(s=>{
 const name=ix(s),raw=market(s,false);
 const a={m:new Map(),five:new Map(),hour:new Map(),f:raw.f,v:new Map(),tick:new Map()};
 if(sep){
  for(const r of read('september/'+name+'-h-'+from+'.json'))a.hour.set(r[0],r);
  for(let u=to;u>=from;u-=300*M)for(const k of ['m','tick']){
   const z=read('september/'+name+'-'+k+'-'+u+'.json');assert(z.length===300);
   for(const row of z)a[k].set(row[0],row);
  }
  const u=from-8*H;
  // Complete the initial 8h signal warmup from the extra 300 one-minute rows and a separate earlier page.
  for(const k of ['m','tick'])for(const row of read('september/'+name+'-'+k+'-'+(from-300*M)+'.json'))a[k].set(row[0],row);
  for(let t=u;t<to;t+=FIVE){
   a.five.set(t,combine(a.m,t,5,M));
   const c=combine(a.tick,t,5,M);c.push(Array.from({length:5},(_,j)=>a.tick.get(t+j*M)[5]).reduce((n,v)=>n+v,0));a.v.set(t,c);
  }
  for(let t=from;t<to;t+=H)a.hour.set(t,combine(a.m,t,60,M));
  if(fs.existsSync(base+'spec/early-funding.json')){
   const early=read('spec/early-funding.json')[s]||[];
   a.f=early.filter(([t])=>t<raw.f[0][0]).concat(raw.f)
  }
  return a;
 }
 const b=raw,tail=market(s,true);
 for(const k of ['five','hour','m','v'])for(const [t,r] of tail[k])if(t>=end)b[k].set(t,r);
 for(const k of ['warm','m','v'])for(const r of read('../data/'+name+'-'+k+'.json'))b[k==='warm'?'hour':k].set(r[0],r);
 for(const k of ['m','v'])for(const r of read('../../data/'+name+'-'+k+'.json'))b[k].set(r[0],r);
 for(const [u,v] of [[from-8*H,from+7*DAY],[cut,to]]){
  for(let t=u;t<v;t+=FIVE)b.five.set(t,combine(b.m,t,5,M));
  for(let t=Math.max(u,from);t<v;t+=H)b.hour.set(t,combine(b.m,t,60,M));
 }
 b.f=b.f.filter(([t])=>t<cut).concat(read('../../data/'+name+'-f.json').filter(([t])=>t>=cut));
 return b;
});
const fundingStart=Math.max(...pairs.map(s=>x[s].f[0][0]));
const verified=Math.max(from,Math.ceil((fundingStart+H+8*H)/DAY)*DAY-8*H);
assert(fundingStart<=from-H);for(const s of pairs){
 const f=x[s].f;
 assert(f.every(([t,r],j)=>Number.isFinite(r)&&(!j||(t>f[j-1][0]&&t-f[j-1][0]<=8*H))));
 assert(f.at(-1)[0]>=to-8*H);
}

fs.mkdirSync(base+'inputs',{recursive:true});
for(const s of pairs){
 const b=x[s],m=[],v=[];
 for(let t=from-(sep?8*H:0);t<to;t+=M){
  const row=b.m.get(t);assert(row[0]===t);m.push(row.slice(1,5));
  if(t%FIVE===0)v.push(b.v.get(t)[5]);
 }
 const f=b.f.filter(([t])=>t>=from-(sep?DAY:0)&&t<to);
 const other=sep?{warm:Array.from({length:100},(_,j)=>b.hour.get(from-(100-j)*H).slice(1,5)),deals:m.map((_,i)=>b.tick.get(from-8*H+i*M).slice(1,6))}:{};
 fs.writeFileSync(base+'inputs/'+stage+'-'+ix(s)+'.json',JSON.stringify({m,v,f,...other}));
 console.log(stage,s,m.length,f.length,v.length);
}
