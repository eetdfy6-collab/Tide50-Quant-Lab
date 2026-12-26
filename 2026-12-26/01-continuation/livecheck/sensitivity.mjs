import {pricePlan,resolveSignal} from './whatif/market.mjs';
import {pairs} from './engine.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=f=>JSON.parse(fs.readFileSync(new URL(f,import.meta.url),'utf8'));
const d=read('sanitized.json'),data=read('candles.json');
const cn=t=>new Date(t+8*3600000).toISOString().slice(0,16).replace('T',' ');
const Q=900000,H=3600000,start=(Math.floor(d.start/Q)+1)*Q;
const wait={},stats={},results=[],signals=[];
for(let t=start;t<=d.signalClose;t+=Q){
 const plan={};
 for(const s of pairs){
  const x=data[s],frame=(k,u,n)=>x[k].filter(r=>r[0]+u<=t).slice(-n);
  const r=frame('rows',Q,32),h=frame('hours',H,100),v=frame('vol',Q,21),p=pricePlan(r,h);
  plan[s]={r,h,v,p};
 }
 for(const s of pairs){
  const {r,h,v,p}=plan[s],peer=plan[pairs.find(a=>a!==s)].p.trend;
  const z=resolveSignal(s,p,h,p.needed?v:null,peer,wait);
  stats[z.reason]=(stats[z.reason]||0)+1;
  const a={s,time:cn(t),trend:z.trend,needed:p.needed,volume:z.v,reason:z.reason,signal:z.code.B||0,kind:z.type.B};
  results.push(a);if(a.signal)signals.push(a);
 }
}
console.log('whatif',JSON.stringify(stats),'checked',results.length,'needed',results.filter(a=>a.needed).length,'signals',JSON.stringify(signals));
const b=JSON.stringify(results,null,1)+'\n';
const f=new URL('whatif/diagnosis.json',import.meta.url);
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
assert.equal(fs.readFileSync(f,'utf8'),b);
