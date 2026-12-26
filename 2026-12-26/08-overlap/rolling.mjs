import {DAY,begin,to,cn,run,table} from './case.mjs';
import assert from 'node:assert/strict';
const a=[];
for(const n of ['EB','W','J','D','H','T','M','P','JP'])for(const m of ['base','double']){
 for(let l=begin;l+30*DAY<=to;l+=DAY){
  const {stat:r}=run(n,m,l,l+30*DAY);
  assert(!r.breach&&r.minHead>0);
  a.push({n,m,from:cn(l),to:cn(l+30*DAY),count:r.n,w:r.w,net:r.net,end:r.net+100,low:r.low,dd:r.dd});
 }
 console.log('PASS rolling',n,m,a.length)
}
assert(a.length===12456);table('windows',a);
