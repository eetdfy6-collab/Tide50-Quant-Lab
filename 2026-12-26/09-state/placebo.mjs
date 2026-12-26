// Retrospective comparison only. Permute precomputed pass flags within
// calendar month, symbol and side. No outcomes enter the reassignment.
import {selected,lookup,identify,hold,prefix} from './predict.mjs';
import {M,H,begin,until,cn,table} from './lab/case.mjs';
import {simulate} from './lab/src/engine.mjs';
import assert from 'node:assert/strict';
const dt=m=>Date.parse(m+'-01T00:00:00+08:00');
const l=hold?begin:dt('2026-01'),h=hold?until:dt('2026-12');
const blocks=new Map();
for(const [bar,a] of selected.V)for(const c of a){
 if(c.bar<l||c.bar>=h)continue;
 const x=lookup.get(identify(c)),bucket=[x.date.slice(0,7),c.s,c.code.L].join('_');
 if(!blocks.has(bucket))blocks.set(bucket,{p:0,arr:[]});
 const b=blocks.get(bucket);b.p+=x.R;b.arr.push([bar,c]);
}
let seed=20261226;
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const draws=[];
for(let j=0;j<=500;j++){
 const pick=j?new Map():selected.R;
 if(j)for(const {p,arr} of blocks.values()){
  const copy=arr.slice();
  for(let i=0;i<p;i++){
   const loc=i+Math.floor(random()*(copy.length-i));[copy[i],copy[loc]]=[copy[loc],copy[i]];
   const [bar,c]=copy[i];
   if(!pick.has(bar))pick.set(bar,[]);pick.get(bar).push(c)
  }
 }
 const {stat:r}=simulate('L',l,h,100,5,6,1,{model:'C',turn:true,maker:2,rule:'tick',E:true,B:true,wave:true,solo:true,volume:true,pick});
 assert(!r.breach&&r.minHead>0);
 draws.push({j,count:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low})
}
table(prefix+'-placebo',draws);
console.log('PASS placebo',prefix,draws[0],draws.slice(1).filter(x=>x.net>=draws[0].net).length,'of 500')
