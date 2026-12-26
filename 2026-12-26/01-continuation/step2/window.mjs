import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
import {plans} from './variants.mjs';
import {cn,DAY,begin,until,home,reserve,test,march,may} from './inputs.mjs';
const section=may?'may':reserve?'fresh':test?(march?'march':'april'):'hist';
const list=[];
for(const lev of [30,100]){
 for(let lo=begin;lo+15*DAY<=until;lo+=DAY){
  for(const [model,id] of Object.entries(plans)){
   const hi=lo+15*DAY;
   const {stat:r,trades}=simulate(id,lo,hi,lev,5,6,1,{ladder:model==='F'});
   assert(trades.every(z=>z.setup>=lo&&z.in>z.signal&&z.out<=hi));
   list.push({section,lev,start:cn(lo),end:cn(hi),model,n:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low,under:trades.filter(z=>z.why==='UNDER').length,breach:r.breach?.at});
  }
 }
}
const cols=Object.keys(list[0]),out='\ufeff'+[cols.join(','),...list.map(z=>cols.map(k=>typeof z[k]==='number'?+z[k].toFixed(9):z[k]??'').join(','))].join('\r\n')+'\r\n';
const f=path.join(home,'step2',section+'-15d.csv');
if(process.argv.includes('--save')&&!fs.existsSync(f)) fs.writeFileSync(f,out,{flag:'wx'});
assert.equal(out,fs.readFileSync(f,'utf8'));console.log('PASS windows',section,list.length);
