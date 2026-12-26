// Secondary robustness analysis. Native OI series only; no daily taker data.
import {H,Q,M,x,pairs,cn,begin,until} from './lab/src/inputs.mjs';
import {signals} from './lab/wave.mjs';
import {table} from './lab/case.mjs';
import {simulate} from './lab/src/flow-engine.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const day=24*H,fmt=s=>Date.parse(s+'T00:00:00+08:00'),end=fmt('2026-12-24')+21*H,rows=[];
const slices={'1H':[['overlap',fmt('2026-10-28')+H,end]],'4H':[['before',fmt('2026-05-02'),fmt('2026-10-28')],['after',fmt('2026-10-28')+H,end]],'1D':[['old',begin,fmt('2026-01-01')],['later',fmt('2026-01-01'),fmt('2026-12-01')]]};
for(const [p,segments] of Object.entries(slices)){
 const step={'1D':day,'4H':4*H,'1H':H}[p];
 const oi={};
 for(const s of pairs){
  const series=JSON.parse(fs.readFileSync('public/'+s.slice(0,3)+'-oi-'+p+'.series','utf8'));
  oi[s]=new Map(series.map(([t,v])=>[+t+step,+v]));
  assert(series.every(([t,v],i)=>+v>0&&(!i||+t-series[i-1][0]===step)))
 }
 const offset=+oi.BTCUSDT.keys().next().value%step;
 for(const [group,l,h] of segments)for(const lag of [0,1]){
  const flags={O:new Map(),I:new Map(),V:new Map()};
  for(const [bar,offers] of signals){
   if(bar+Q<=l||bar>=h)continue;
   for(const c of offers){
    if(c.bar<l||c.bar>=h||c.ratio<1)continue;
    const t=Math.floor((c.bar-offset)/step)*step+offset-lag*step,b=oi[c.s];
    assert(t<=c.bar&&b.has(t)&&b.has(t-step));
    const k=b.get(t)-b.get(t-step);
    for(const id of ['V',k>0?'I':k<0?'O':null]){
     if(!id)continue;
     if(!flags[id].has(bar))flags[id].set(bar,[]);
     flags[id].get(bar).push(c)
    }
   }
  }
  for(const id of ['V','O','I'])for(const factor of [1,2]){
   const {stat:r}=simulate('L',l,h,100,5*factor,6*factor,1,{model:'C',turn:true,maker:2*factor,rule:'tick',wave:true,solo:true,volume:true,pick:flags[id]});
   assert(!r.breach&&r.minHead>0);
   rows.push({p,group,lag,id,factor,start:cn(l),end:cn(h),n:r.n,w:r.w,wr:r.wr,net:r.net,dd:r.dd,reb65:r.net+.65*r.fees});
  }
 }
}
table('oi-only',rows);console.log('PASS OI-only',rows.length)
