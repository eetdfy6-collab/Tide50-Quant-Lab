import {pricePlan,resolveSignal} from './market.mjs';
import {derive} from './candidate.mjs';
import {pairs} from './engine.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=f=>JSON.parse(fs.readFileSync(new URL(f,import.meta.url),'utf8'));
const d=read('sanitized.json'),data=read('candles.json');
const cn=t=>new Date(t+8*3600000).toISOString().slice(0,19).replace('T',' ');
const Q=900000,H=3600000,start=(Math.floor(d.start/Q)+1)*Q;
const results=[],waiting={},reasons={};
let passed=0,subs=0,full=0,all=0;
for(let t=start;t<=d.signalClose;t+=Q){
 const plan={},time=d.ticks.find(a=>a>=t);
 assert(time&&time-t<300000);
 for(const s of pairs){
  const x=data[s],frame=(k,u,n)=>x[k].filter(r=>r[0]+u<=t).slice(-n);
  const r=frame('rows',Q,32),h=frame('hours',H,100),v=frame('vol',Q,21),p=pricePlan(r,h);
  assert.equal(r.at(-1)[0]+Q,t);
  assert.equal(h.at(-1)[0]+H,Math.floor(t/H)*H);
  plan[s]={r,h,v,p};
 }
 for(const s of pairs){
  const {r,h,v,p}=plan[s], peer=plan[pairs.find(a=>a!==s)].p.trend;
  const z=resolveSignal(s,p,h,p.needed?v:null,peer,waiting);
  const i=derive(r,h,v);
  if(!p.needed)assert(!i.side);
  const group=h.slice(-24),upper=Math.max(...group.map(a=>a[2])),lower=Math.min(...group.map(a=>a[3])),close=h.at(-1)[4];
  const pct=100*(close-lower)/(upper-lower);
  assert.equal(z.trend,pct>65?1:pct<35?-1:0);
  reasons[s]??={};reasons[s][z.reason]=(reasons[s][z.reason]||0)+1;
  all++;passed+=+p.needed;full+=+!!z.code.B;subs+=+(i.volumeRatio>=3);
  results.push({time:cn(t),asset:s,firstTick:cn(time),hourClose:close,low24:lower,high24:upper,location:pct,atrPct:100*i.atr/i.close,channel:i.edge,mark:i.close,vRatio:i.volumeRatio,priceCandidate:+p.needed,side:z.code.B||0,reason:z.reason});
 }
}
console.log('start',cn(d.start),'last',cn(d.last),'bars',all,'candidates',passed,'signals',full,'vr>=3',subs,'reasons',JSON.stringify(reasons));
for(const s of pairs){
 const a=results.filter(v=>v.asset===s);
 console.log(s,'last',JSON.stringify(a.at(-1)),'maxVolume',Math.max(...a.map(z=>z.vRatio)).toFixed(2),'first',a[0].time);
 assert.equal(a.at(-1).reason,d.status[s]);
}
assert.equal(passed,d.volume.candidates);
const k=Object.keys(results[0]),b='\ufeff'+[k.join(','),...results.map(v=>k.map(j=>typeof v[j]==='number'?+v[j].toFixed(6):v[j]).join(','))].join('\r\n')+'\r\n';
const f=new URL('checks.csv',import.meta.url);
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});assert.equal(fs.readFileSync(f,'utf8'),b);
