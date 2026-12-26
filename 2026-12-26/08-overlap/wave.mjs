import {sig} from './regime.mjs';
import {x,pairs,M,H,Q,FIVE,begin,until} from './src/inputs.mjs';
import assert from 'node:assert/strict';
export const signals=new Map(),regimes=new Map();
let total=0,flatCount=0,seen=0;
for(let t=begin;t<until;t+=FIVE){
 const bar=Math.floor(t/Q)*Q,all=sig.get(bar);
 if(bar===t)regimes.set(bar,{});
 for(const s of pairs){
  const f=all[s],sym=x[s],r=sym.five.get(t-FIVE);
  assert(r[0]+FIVE===t&&f.bar<=t);
  const start=t-73*FIVE;
  let high=-Infinity,low=Infinity,v=0;
  for(let u=start;u<t-FIVE;u+=FIVE){
   const a=sym.five.get(u);assert(a[0]+FIVE<=t-FIVE);
   high=Math.max(high,a[2]);low=Math.min(low,a[3]);
   if(u>=t-21*FIVE)v+=sym.v.get(u)[5];
  }
  const w=high-low,mid=(high+low)/2,lower=low+.15*w,upper=high-.15*w;
  let prev=0,cross=0;
  for(let u=start+2*FIVE;u<t-FIVE;u+=Q){
   const side=Math.sign(sym.five.get(u)[4]-mid);
   if(side&&prev&&side!==prev)cross++;if(side)prev=side;
  }
  const flat=all.BTCUSDT.er<.30&&all.ETHUSDT.er<.30&&cross>=2;
  if(t===bar){regimes.get(t)[s]=flat;flatCount+=+flat;seen++}
  if(f.er>=.30||w<=0||!(f.atr>0))continue;
  const down=r[3]<=lower,up=r[2]>=upper;if(down===up)continue;
  const d=down&&r[4]>lower&&r[4]<mid&&r[4]>r[1]?1:up&&r[4]<upper&&r[4]>mid&&r[4]<r[1]?-1:0;
  if(!d)continue;
  const edge=d>0?low:high,extreme=d>0?Math.min(low,r[3]):Math.max(high,r[2]);
  const box={high:upper,low:lower,mid,extreme,limit:d>0?lower:upper,crossed:extreme!==edge};
  const c={s,bar:t,wave:1,close:r[4],flat,atr:f.atr,trend:f.trend,er:f.er,rate:f.rate,v:f.v,box,ratio:v>0?20*sym.v.get(t-FIVE)[5]/v:0,
   extras:{L:{origin:t,reference:r[4],atr:f.atr,box,vwap:true}},code:{L:d},start:{L:t},edges:{L:edge},type:{L:'range'}};
  if(!signals.has(bar))signals.set(bar,[]);signals.get(bar).push(c);total++;
 }
}
console.log('WAVE candidates',total,'flat',flatCount,'of',seen);
