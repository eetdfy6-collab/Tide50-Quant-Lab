// Rebuild each independent nightly signal state using the exported cloud rules, then use offline fill assumptions.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {simulate} from './step2/engine.mjs';
import {sig} from './step2/variants.mjs';
import {cn,DAY,begin,until,home,reserve,test,march,may,M,Q,H,FIVE,pairs,x,bars} from './step2/inputs.mjs';
import {pricePlan,resolveSignal} from './livecheck/market.mjs';
const section=may?'may':reserve?'fresh':test?(march?'march':'april'):'hist';
const list=[];
for(let day=begin;day+DAY+8*H+19*M<=until;day+=DAY){
 const lo=day+21*H+Q,hi=day+DAY+8*H+19*M;
 const waiting={},original=new Map();
 let calls=0,needed=0,signals=0;
 for(let t=lo;t<hi;t+=Q){
  const plan={},row={};
  for(const s of pairs){
   const b=x[s],r=bars(b,t,Q,32),h=Array.from({length:100},(_,j)=>b.hour.get(Math.floor(t/H)*H-(100-j)*H));
   const v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,1,2].reduce((n,k)=>n+b.v.get(u+k*FIVE)[5],0)]});
   const p=pricePlan(r,h);
   plan[s]={p,h,v};calls++;needed+=+p.needed;
  }
  for(const s of pairs){
   const {p,h,v}=plan[s],peer=plan[pairs.find(v=>v!==s)].p.trend;
   const f=resolveSignal(s,p,h,p.needed?v:null,peer,waiting);
   signals+=+!!f.code.B;
   assert(!f.code.B||f.start.B>=lo);
   row[s]=f;
  }
  original.set(t,sig.get(t));sig.set(t,row);
 }
 assert.equal(calls,90);
 const {stat:r}=simulate('B',lo,hi,30,5,6,1);
 assert(!r.breach&&r.n<=signals&&signals<=needed);
 list.push({section,first:cn(lo),last:cn(hi-M),checks:calls,priceCandidates:needed,entrySignals:signals,opens:r.n});
 for(const [t,row] of original)sig.set(t,row);
}
const cols=Object.keys(list[0]),out='\ufeff'+[cols.join(','),...list.map(z=>cols.map(k=>z[k]).join(','))].join('\r\n')+'\r\n';
const f=path.join(home,section+'-nights.csv');
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,out,{flag:'wx'});
assert.equal(fs.readFileSync(f,'utf8'),out);
console.log('PASS nights',section,list.length,'no candidates',list.filter(z=>!z.priceCandidates).length,'no signals',list.filter(z=>!z.entrySignals).length,'no trades',list.filter(z=>!z.opens).length);
